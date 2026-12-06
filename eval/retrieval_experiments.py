"""Free retrieval experiments (no LLM). Compare retrieval settings on the answerable questions."""
import json
import sys
from pathlib import Path

import chromadb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))
from ingest import DOC_DIRS  # noqa: E402
from run import parse_questions  # noqa: E402

client = chromadb.PersistentClient(path=str(ROOT / ".chroma"))
chunks = client.get_collection("runbooks")

# Whole-document index: one entry per file (for experiment 3).
try:
    client.delete_collection("whole_docs")
except Exception:
    pass
docs = client.create_collection("whole_docs")
for d in DOC_DIRS:
    for path in sorted(d.glob("*.md")):
        if not path.name.startswith("_"):
            docs.add(ids=[path.name], documents=[path.read_text(encoding="utf-8")], metadatas=[{"file": path.name}])


def top_chunks(q, k):
    r = chunks.query(query_texts=[q], n_results=k)
    return list(zip([m["file"] for m in r["metadatas"][0]], r["documents"][0]))


def capped(q, k, per_file):
    """Take chunks in rank order, but at most `per_file` from any one file."""
    out, count = [], {}
    for f, text in top_chunks(q, 30):
        if count.get(f, 0) < per_file:
            out.append((f, text))
            count[f] = count.get(f, 0) + 1
        if len(out) == k:
            break
    return out


def whole(q, k):
    r = docs.query(query_texts=[q], n_results=k)
    return list(zip([m["file"] for m in r["metadatas"][0]], r["documents"][0]))


EXPERIMENTS = [
    ("baseline: top 4 chunks", lambda q: top_chunks(q, 4)),
    ("k = 6 chunks", lambda q: top_chunks(q, 6)),
    ("k = 8 chunks", lambda q: top_chunks(q, 8)),
    ("k = 12 chunks", lambda q: top_chunks(q, 12)),
    ("top 4 chunks, max 2 per file", lambda q: capped(q, 4, 2)),
    ("top 4 chunks, max 1 per file", lambda q: capped(q, 4, 1)),
    ("whole docs, top 2 files", lambda q: whole(q, 2)),
    ("whole docs, top 3 files", lambda q: whole(q, 3)),
]

qs = [q for q in parse_questions(ROOT / "eval" / "questions.md") if q["answerable"]]
results = []
print(f"{'experiment':34} {'recall':>8} {'files':>6} {'chars':>7}  misses")
for name, fn in EXPERIMENTS:
    hit, files, chars, misses = 0, 0, 0, []
    for q in qs:
        res = fn(q["question"])
        got = {f for f, _ in res}
        files += len(got)
        chars += sum(len(t) for _, t in res)
        if all(s in got for s in q["sources"]):
            hit += 1
        else:
            misses.append(q["id"])
    n = len(qs)
    results.append({"experiment": name, "file_recall": hit / n, "avg_files": files / n, "avg_chars": chars // n, "misses": misses})
    print(f"{name:34} {hit/n:>7.0%} {files/n:>6.1f} {chars//n:>7}  {','.join(misses) or '-'}")

(ROOT / "eval" / "retrieval_experiments.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
