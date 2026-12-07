"""Runbook freshness: flag runbooks whose "Last updated" date is older than MAX_AGE_DAYS (SLO.md: 0 stale).

Run: python src/freshness.py            (exit code 1 if any runbook is stale or has no readable date)
Only runbooks are checked. Post-incident reviews describe a past event, so their age is not a defect."""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNBOOK_DIR = ROOT / "data" / "runbooks"
MAX_AGE_DAYS = 90
_DATE = re.compile(r"^-\s*Last updated:\s*(\d{4}-\d{2}-\d{2})\s*$", re.MULTILINE)


def last_updated(path: Path):
    """The runbook's Last updated date, or None if the line is missing or not a real date."""
    m = _DATE.search(path.read_text(encoding="utf-8"))
    try:
        return date.fromisoformat(m.group(1)) if m else None
    except ValueError:
        return None


def check(today=None, directory=RUNBOOK_DIR, max_age=MAX_AGE_DAYS):
    """One row per runbook: {file, updated, age_days, status}. status is ok, stale or unknown.
    A missing or invalid date is "unknown" and counts as not fresh: we cannot vouch for it."""
    today = today or date.today()
    rows = []
    for path in sorted(directory.glob("*.md")):
        if path.name.startswith("_"):  # the template
            continue
        d = last_updated(path)
        if d is None:
            rows.append({"file": path.name, "updated": None, "age_days": None, "status": "unknown"})
            continue
        age = (today - d).days
        rows.append({"file": path.name, "updated": d.isoformat(), "age_days": age,
                     "status": "stale" if age > max_age else "ok"})
    return rows


def not_fresh(today=None, directory=RUNBOOK_DIR, max_age=MAX_AGE_DAYS):
    """Names of runbooks that are stale or have no readable date."""
    return {r["file"] for r in check(today, directory, max_age) if r["status"] != "ok"}


def main(argv):
    rows = check()
    bad = [r for r in rows if r["status"] != "ok"]
    for r in sorted(rows, key=lambda r: -(r["age_days"] if r["age_days"] is not None else 10**6)):
        age = "no date" if r["age_days"] is None else f"{r['age_days']} days"
        print(f"{r['status'].upper():8} {r['file']:42} updated {r['updated'] or '-':10} ({age})")
    print(f"\n{len(bad)} of {len(rows)} runbooks not fresh (limit {MAX_AGE_DAYS} days).")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
