"""Free experiment: does expanding the top files with their key sections fix answer-section misses?
Metrics: file recall, section recall (all labelled file::section chunks retrieved), context size."""
import json
import sys
from pathlib import Path

import chromadb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))
from run import parse_questions  # noqa: E402

col = chromadb.PersistentClient(path=str(ROOT / ".chroma")).get_collection("runbooks")
labels = json.loads((ROOT / "eval" / "source_sections.json").read_text(encoding="utf-8"))
KEY = {"Overview", "Symptoms", "Steps", "Escalation"}


def ranked(q, n=30):
    r = col.query(query_texts=[q], n_results=n)
    return [(m["file"], m["section"], d) for d, m in zip(r["documents"][0], r["metadatas"][0])]


def capped(q, k, per_file=2):
    out, cnt = [], {}
    for f, s, d in ranked(q):
        if cnt.get(f, 0) < per_file:
            out.append((f, s, d)); cnt[f] = cnt.get(f, 0) + 1
        if len(out) == k:
            break
    return out


def file_chunks(f):
    r = col.get(where={"file": f})
    return [(m["file"], m["section"], d) for d, m in zip(r["documents"], r["metadatas"])]


def expand(q, n_files, k=4, sections=KEY):
    base = capped(q, k)
    files = list(dict.fromkeys(f for f, _, _ in base))[:n_files]
    have = {(f, s) for f, s, _ in base}
    extra = []
    for f in files:
        is_review = f[:2] == "20"  # post-incident reviews: include every section (they are short)
        for c in file_chunks(f):
            if (c[0], c[1]) not in have and (is_review or c[1] in sections):
                extra.append(c); have.add((c[0], c[1]))
    return base + extra


def whole_top1(q, k=4):
    base = capped(q, k)
    top = base[0][0]
    have = {(f, s) for f, s, _ in base}
    return base + [c for c in file_chunks(top) if (c[0], c[1]) not in have]


EXPERIMENTS = [
    ("current: top 4, max 2 per file", lambda q: capped(q, 4)),
    ("k = 6, max 2 per file", lambda q: capped(q, 6)),
    ("k = 8, max 2 per file", lambda q: capped(q, 8)),
    ("top 4 + key sections of top 1 file", lambda q: expand(q, 1)),
    ("top 4 + key sections of top 2 files", lambda q: expand(q, 2)),
    ("top 4 + key sections of top 3 files", lambda q: expand(q, 3)),
    ("top 4 + whole top-1 file", whole_top1),
]

qs = [q for q in parse_questions(ROOT / "eval" / "questions.md") if q["answerable"]]
results = []
print(f"{'experiment':38} {'file':>6} {'section':>8} {'chars':>7}  section misses")
for name, fn in EXPERIMENTS:
    fh = sh = chars = 0
    miss = []
    for q in qs:
        res = fn(q["question"])
        files = {f for f, _, _ in res}
        secs = {f"{f}::{s}" for f, s, _ in res}
        chars += sum(len(d) for _, _, d in res)
        fh += all(s in files for s in q["sources"])
        if all(x in secs for x in labels[q["id"]]):
            sh += 1
        else:
            miss.append(q["id"])
    n = len(qs)
    results.append({"experiment": name, "file_recall": fh / n, "section_recall": sh / n, "avg_chars": chars // n, "section_misses": miss})
    print(f"{name:38} {fh/n:>6.0%} {sh/n:>8.0%} {chars//n:>7}  {','.join(miss) or '-'}")

(ROOT / "eval" / "section_experiments.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
