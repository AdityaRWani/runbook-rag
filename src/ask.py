"""Answer a question from the runbooks, with citations. Refuses when the documents do not contain the answer."""
import os
import re
import time

import chromadb
from anthropic import Anthropic
from dotenv import load_dotenv

from ingest import ROOT

load_dotenv(ROOT / ".env")
MODEL = os.getenv("RAG_MODEL", "claude-haiku-5-5")
TOP_K = int(os.getenv("RAG_TOP_K", "4"))
MAX_PER_FILE = int(os.getenv("RAG_MAX_PER_FILE", "2"))  # per-file cap; set high to disable
CANDIDATES = int(os.getenv("RAG_CANDIDATES", "30"))  # how deep to look before applying the cap
EXPAND_FILES = int(os.getenv("RAG_EXPAND_FILES", "0"))  # 0 = off; N = add key sections of the top N files
KEY_SECTIONS = {"Overview", "Symptoms", "Steps", "Escalation"}
REFUSAL = "I don't know based on the runbooks."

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
    reviews are short, so all their sections are added. Off by default: set RAG_EXPAND_FILES=1."""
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


def ask(question: str, k: int = TOP_K):
    t0 = time.perf_counter()
    chunks = retrieve(question, k)
    context = "\n\n".join(f"[{c['file']}]\n{c['text']}" for c in chunks)
    msg = Anthropic().messages.create(
        model=MODEL,
        max_tokens=2000,  # headroom: thinking blocks count toward this limit
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Excerpts:\n{context}\n\nQuestion: {question}"}],
    )
    answer = text_of(msg)
    cited = sorted(set(re.findall(r"\[([\w\-.]+\.md)\]", answer)))
    return {
        "answer": answer,
        "cited": cited,
        "retrieved": [c["file"] for c in chunks],
        "refused": REFUSAL in answer,
        "latency_s": time.perf_counter() - t0,
        "tokens_in": msg.usage.input_tokens,
        "tokens_out": msg.usage.output_tokens,
    }


if __name__ == "__main__":
    import sys

    r = ask(" ".join(sys.argv[1:]))
    print(r["answer"], "\n\ncited:", r["cited"], f"\nlatency: {r['latency_s']:.1f}s")
