"""Answer a question from the runbooks, with citations, as a reliable service.

Failure behaviour (see SLO.md): the model call has a timeout, retries with backoff, a circuit breaker and
a spend cap. When the model path is unavailable the caller gets the most relevant runbook excerpts
(outcome "fallback") instead of an error. Refuses when the documents do not contain the answer."""
import os
import re
import time

import chromadb
from anthropic import Anthropic, APIConnectionError, InternalServerError, RateLimitError
from dotenv import load_dotenv

import metrics
from freshness import not_fresh
from ingest import ROOT
from reliability import Budget, CircuitBreaker, call_with_retries, cost_usd, estimate_cost

load_dotenv(ROOT / ".env")
MODEL = os.getenv("RAG_MODEL", "claude-haiku-5-5")
TOP_K = int(os.getenv("RAG_TOP_K", "4"))
MAX_PER_FILE = int(os.getenv("RAG_MAX_PER_FILE", "2"))  # per-file cap; set high to disable
CANDIDATES = int(os.getenv("RAG_CANDIDATES", "30"))  # how deep to look before applying the cap
EXPAND_FILES = int(os.getenv("RAG_EXPAND_FILES", "1"))  # N = add key sections of the top N files; 0 = off
KEY_SECTIONS = {"Overview", "Symptoms", "Steps", "Escalation"}
REFUSAL = "I don't know based on the runbooks."

# Reliability settings
MAX_TOKENS = 2000  # headroom: thinking blocks count toward this limit
REQUEST_TIMEOUT = float(os.getenv("RAG_REQUEST_TIMEOUT", "10"))  # seconds per model attempt
MAX_ATTEMPTS = int(os.getenv("RAG_MAX_ATTEMPTS", "3"))
BASE_DELAY = float(os.getenv("RAG_BASE_DELAY", "0.5"))  # first backoff step, doubles each retry
DEADLINE_S = float(os.getenv("RAG_DEADLINE_S", "20"))  # no new attempt after this much total time
MAX_COST_PER_QUERY = float(os.getenv("RAG_MAX_COST_PER_QUERY", "0.01"))  # worst-case estimate, dollars
BUDGET_USD = float(os.getenv("RAG_BUDGET_USD", "1.00"))  # total spend allowed per process
FAKE = os.getenv("RAG_FAKE_LLM") == "1"
# Errors worth retrying: network problems and timeouts, rate limits, server errors. Not auth or bad requests.
RETRYABLE = (APIConnectionError, RateLimitError, InternalServerError)  # APITimeoutError is an APIConnectionError

BREAKER = CircuitBreaker(
    threshold=int(os.getenv("RAG_BREAKER_THRESHOLD", "3")),
    cooldown_s=float(os.getenv("RAG_BREAKER_COOLDOWN_S", "30")),
    on_change=lambda is_open: metrics.BREAKER_OPEN.set(1 if is_open else 0),
)
BUDGET = Budget(BUDGET_USD)
metrics.BUDGET_REMAINING.set(BUDGET.remaining())

SYSTEM = f"""You answer on-call questions using ONLY the numbered runbook excerpts provided.
Rules:
- If the excerpts do not contain the answer, reply exactly: {REFUSAL}
- Never invent commands, numbers, names or steps.
- Be concise. Give commands exactly as written.
- Cite the source file names you used in square brackets, for example [relay-consumer-lag.md]."""


def _collection():
    return chromadb.PersistentClient(path=str(ROOT / ".chroma")).get_collection("runbooks")


def retrieve(question: str, k: int = TOP_K, max_per_file: int = MAX_PER_FILE):
    """Top-k chunks by similarity, taking at most `max_per_file` from any one file.

    Without the cap, one file's chunks can fill the whole top k and crowd out the second
    file a question needs (see eval/RESULTS.md, retrieval experiments)."""
    res = _collection().query(query_texts=[question], n_results=CANDIDATES)
    out, per_file = [], {}
    for d, m in zip(res["documents"][0], res["metadatas"][0]):
        if per_file.get(m["file"], 0) >= max_per_file:
            continue
        per_file[m["file"]] = per_file.get(m["file"], 0) + 1
        out.append({"file": m["file"], "section": m["section"], "text": d})
        if len(out) == k:
            break
    return _expand(out) if EXPAND_FILES else out


def _expand(chunks):
    """Add the key sections (Overview, Symptoms, Steps, Escalation) of the top-ranked files.

    The per-file cap can leave the answer section of the right file out (Q18, Q19). Post-incident
    reviews are short, so all their sections are added. On by default (scored 92% vs 80% without); set RAG_EXPAND_FILES=0 to turn off."""
    have = {(c["file"], c["section"]) for c in chunks}
    out = list(chunks)
    for f in list(dict.fromkeys(c["file"] for c in chunks))[:EXPAND_FILES]:
        got = _collection().get(where={"file": f})
        for d, m in zip(got["documents"], got["metadatas"]):
            wanted = f.startswith("20") or m["section"] in KEY_SECTIONS  # "20..." = post-incident review
            if wanted and (f, m["section"]) not in have:
                out.append({"file": f, "section": m["section"], "text": d})
                have.add((f, m["section"]))
    return out


def text_of(msg) -> str:
    """Join the text blocks of a response. Some models return thinking blocks first; skip those."""
    return "".join(b.text for b in msg.content if getattr(b, "type", None) == "text").strip()


_client = None


def _llm_call(context: str, question: str):
    """One model attempt. Returns (answer text, tokens in, tokens out)."""
    if FAKE:
        import fake_llm

        return fake_llm.call(context, question)
    global _client
    if _client is None:
        _client = Anthropic(timeout=REQUEST_TIMEOUT, max_retries=0)  # retries are ours, so they are counted
    msg = _client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Excerpts:\n{context}\n\nQuestion: {question}"}],
    )
    return text_of(msg), msg.usage.input_tokens, msg.usage.output_tokens


def _fallback_answer(chunks, reason):
    lines = [f"The answer service is degraded ({reason}). Most relevant runbook excerpts, unprocessed:", ""]
    for c in chunks[:3]:
        snippet = " ".join(c["text"].split())[:350]
        lines.append(f"[{c['file']}] {c['section']}: {snippet}")
    return "\n".join(lines)


def _finish(t0, outcome, answer, chunks, reason=None, attempts=0, tokens_in=0, tokens_out=0):
    cost = cost_usd(tokens_in, tokens_out) or 0.0
    if cost:
        BUDGET.add(cost)
        metrics.COST.inc(cost)
    metrics.BUDGET_REMAINING.set(BUDGET.remaining())
    latency = time.perf_counter() - t0
    metrics.REQUESTS.labels(outcome).inc()
    metrics.LATENCY.observe(latency)
    metrics.TOKENS.labels("in").inc(tokens_in)
    metrics.TOKENS.labels("out").inc(tokens_out)
    if outcome == "fallback":
        metrics.FALLBACKS.labels(reason.split(":")[0]).inc()
    cited = sorted(set(re.findall(r"\[([\w\-.]+\.md)\]", answer)))
    return {
        "answer": answer,
        "cited": cited,
        "stale_sources": sorted(set(cited or [c["file"] for c in chunks]) & not_fresh()),
        "retrieved": [c["file"] for c in chunks],
        "refused": REFUSAL in answer,
        "outcome": outcome,
        "reason": reason,
        "attempts": attempts,
        "latency_s": latency,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": cost,
    }


def ask(question: str, k: int = TOP_K):
    t0 = time.perf_counter()
    try:
        chunks = retrieve(question, k)
    except Exception as e:  # index missing or unreadable: nothing useful to return
        return _finish(t0, "error", "The runbook index is unavailable. Use the runbooks directly or escalate.",
                       [], reason=f"retrieval_failed: {type(e).__name__}")
    if not chunks:
        return _finish(t0, "refused", REFUSAL, chunks, reason="no_chunks")

    context = "\n\n".join(f"[{c['file']}]\n{c['text']}" for c in chunks)
    est = estimate_cost(len(SYSTEM) + len(context) + len(question), MAX_TOKENS)  # None if prices unset
    reason = None
    if not BREAKER.allow():
        reason = "breaker_open"
    elif est is not None and est > MAX_COST_PER_QUERY:
        reason = "query_cost_cap"
    elif est is not None and not BUDGET.can_spend(est):
        reason = "budget_exhausted"
    if reason:
        return _finish(t0, "fallback", _fallback_answer(chunks, reason), chunks, reason=reason)

    try:
        (answer, tin, tout), attempts = call_with_retries(
            lambda: _llm_call(context, question), RETRYABLE, MAX_ATTEMPTS, BASE_DELAY, DEADLINE_S,
            on_attempt=lambda r: metrics.LLM_ATTEMPTS.labels(r).inc(),
        )
    except Exception as e:
        BREAKER.record(False)
        reason = f"llm_failed: {type(e).__name__}"
        return _finish(t0, "fallback", _fallback_answer(chunks, "model unavailable"), chunks,
                       reason=reason, attempts=MAX_ATTEMPTS)
    BREAKER.record(True)
    outcome = "refused" if REFUSAL in answer else "answered"
    return _finish(t0, outcome, answer, chunks, attempts=attempts, tokens_in=tin, tokens_out=tout)


if __name__ == "__main__":
    import sys

    r = ask(" ".join(sys.argv[1:]))
    print(r["answer"], "\n\ncited:", r["cited"], f"\nlatency: {r['latency_s']:.1f}s | outcome: {r['outcome']}")
