"""Chunk runbooks and post-incident reviews by heading and load them into a local Chroma store."""
import re
from pathlib import Path

import chromadb

ROOT = Path(__file__).resolve().parent.parent
DOC_DIRS = [ROOT / "data" / "runbooks", ROOT / "data" / "postmortems"]


def chunk_file(path: Path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    sections, current, buf = [], "Overview", []
    for line in lines:
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            if any(b.strip() for b in buf):
                sections.append((current, "\n".join(buf).strip()))
            current, buf = line[3:].strip(), []
        else:
            buf.append(line)
    if any(b.strip() for b in buf):
        sections.append((current, "\n".join(buf).strip()))
    # Prefix every chunk with the title so it is retrievable on its own.
    return [(sec, f"{title}\n## {sec}\n{body}") for sec, body in sections]


def build(db_path=None):
    client = chromadb.PersistentClient(path=str(db_path or ROOT / ".chroma"))
    try:
        client.delete_collection("runbooks")
    except Exception:
        pass
    col = client.create_collection("runbooks")
    ids, docs, metas = [], [], []
    for d in DOC_DIRS:
        for path in sorted(d.glob("*.md")):
            if path.name.startswith("_"):
                continue
            for i, (sec, chunk) in enumerate(chunk_file(path)):
                ids.append(f"{path.name}::{i}")
                docs.append(chunk)
                metas.append({"file": path.name, "section": sec})
    col.add(ids=ids, documents=docs, metadatas=metas)
    return len(ids)


if __name__ == "__main__":
    print(f"Indexed {build()} chunks")
