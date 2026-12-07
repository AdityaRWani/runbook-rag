"""Run the evaluation set. Use --retrieval-only to test retrieval without any API call (free)."""
import argparse
import json
import os
import re
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from ask import MODEL, REFUSAL, TOP_K, ask, retrieve, text_of  # noqa: E402


EVAL_SET = "v2"  # bump when expected answers change; history.csv records which set scored each run


def parse_questions(path):
    qs, cur = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^- id:\s*(\S+)", line)
        if m:
            cur = {"id": m.group(1)}
            qs.append(cur)
            continue
        m = re.match(r"^\s+(question|answerable|expected_answer|source_file):\s*(.*)$", line)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip()
    for q in qs:
        q["answerable"] = q.get("answerable") == "yes"
        q["sources"] = [] if q.get("source_file") == "none" else [s.strip() for s in q["source_file"].split(",")]
    return qs


def judge(question, expected, actual):
    from anthropic import Anthropic

    msg = Anthropic().messages.create(
        model=MODEL,
        max_tokens=1000,  # headroom for thinking blocks
        messages=[{"role": "user", "content": (
            "Grade an answer against the expected answer. The answer is CORRECT if it contains the key facts "
            "of the expected answer and nothing that contradicts it. Reply with one word: CORRECT or INCORRECT.\n\n"
            f"Question: {question}\nExpected: {expected}\nActual: {actual}")}],
    )
    return text_of(msg).upper().startswith("CORRECT")


def p95(values):
    return sorted(values)[max(0, int(round(0.95 * len(values))) - 1)] if values else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrieval-only", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--questions", default=str(ROOT / "eval" / "questions.md"), help="question file to score")
    ap.add_argument("--eval-set", default=EVAL_SET, help="label recorded in history.csv (e.g. heldout-v1)")
    a = ap.parse_args()
    qs = parse_questions(Path(a.questions))[: a.limit]
    rows = []
    for q in qs:
        if a.retrieval_only:
            hits = [c["file"] for c in retrieve(q["question"])]
            rows.append({**q, "retrieved": hits, "hit": all(s in hits for s in q["sources"]) if q["answerable"] else None})
        else:
            r = ask(q["question"])
            if q["answerable"]:
                correct = (not r["refused"]) and judge(q["question"], q["expected_answer"], r["answer"])
                cited_ok = any(s in r["cited"] for s in q["sources"])
            else:
                correct, cited_ok = r["refused"], None
            rows.append({**q, **r, "correct": correct, "cited_ok": cited_ok})

    ans = [r for r in rows if r["answerable"]]
    unans = [r for r in rows if not r["answerable"]]
    if a.retrieval_only:
        recall = sum(r["hit"] for r in ans) / len(ans)
        print(f"Retrieval recall@{TOP_K} (all expected sources in top {TOP_K}): {recall:.0%} ({sum(r['hit'] for r in ans)}/{len(ans)})")
        for r in ans:
            if not r["hit"]:
                print(f"  MISS {r['id']}: wanted {r['sources']} got {r['retrieved']}")
        return
    fb = sum(r.get("outcome") == "fallback" for r in rows)
    if fb:
        print(f"WARNING: {fb} questions got a fallback response (model path degraded); accuracy is understated")
    acc = sum(r["correct"] and r["cited_ok"] for r in ans) / len(ans)
    ref = sum(r["correct"] for r in unans) / len(unans) if unans else 1.0
    lat = p95([r["latency_s"] for r in rows])
    tin, tout = sum(r["tokens_in"] for r in rows), sum(r["tokens_out"] for r in rows)
    pin, pout = os.getenv("PRICE_IN_PER_M"), os.getenv("PRICE_OUT_PER_M")
    cost = f"${(tin * float(pin) + tout * float(pout)) / 1e6 / len(rows) * 100:.2f}" if pin and pout else "n/a"
    print(f"Accuracy {acc:.0%} | Refusal {ref:.0%} | p95 {lat:.1f}s | tokens in/out {tin}/{tout} | cost/100q {cost}")
    for r in rows:
        if not (r["correct"] and (r["cited_ok"] in (True, None))):
            print(f"  FAIL {r['id']}: {r['answer'][:120]!r} cited={r['cited']}")
    out = ROOT / "eval" / "results"
    out.mkdir(exist_ok=True)
    stamp = date.today().isoformat()
    (out / f"{stamp}-{a.note or 'run'}.local.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    hist = ROOT / "eval" / "history.csv"
    if not hist.exists():
        hist.write_text("date,change,eval_set,accuracy,refusal,p95_s,cost_per_100q" + chr(10), encoding="utf-8")
    with open(hist, "a", encoding="utf-8") as f:
        f.write(f"{stamp},{(a.note or MODEL).replace(',', ' ')},{a.eval_set},{acc:.2f},{ref:.2f},{lat:.1f},{cost.lstrip('$')}" + chr(10))

if __name__ == "__main__":
    main()
