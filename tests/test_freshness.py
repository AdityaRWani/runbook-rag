"""Freshness check tests. No network, no API key. Run: python -m unittest discover -s tests -v"""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import freshness  # noqa: E402

TODAY = date(2026, 12, 7)


def runbook(updated_line):
    return f"# Runbook: x\n\n- System: demo\n{updated_line}\n- Severity guide: none\n\n## Steps\n1. do it\n"


class Freshness(unittest.TestCase):
    def check(self, files):
        with tempfile.TemporaryDirectory() as d:
            for name, text in files.items():
                (Path(d) / name).write_text(text, encoding="utf-8")
            return {r["file"]: r for r in freshness.check(TODAY, Path(d))}

    def test_boundary_is_90_days_inclusive(self):
        r = self.check({"a.md": runbook("- Last updated: 2026-09-08"),   # exactly 90 days: fresh
                        "b.md": runbook("- Last updated: 2026-09-07")})   # 91 days: stale
        self.assertEqual((r["a.md"]["age_days"], r["a.md"]["status"]), (90, "ok"))
        self.assertEqual((r["b.md"]["age_days"], r["b.md"]["status"]), (91, "stale"))

    def test_missing_or_invalid_date_is_not_fresh(self):
        r = self.check({"none.md": "# Runbook: x\n\n## Steps\n1. go\n",
                        "bad.md": runbook("- Last updated: 2026-13-45"),
                        "words.md": runbook("- Last updated: last week")})
        for name in r:
            self.assertEqual(r[name]["status"], "unknown", name)

    def test_template_and_non_markdown_are_skipped(self):
        r = self.check({"_TEMPLATE.md": runbook("- Last updated: YYYY-MM-DD"), "notes.txt": "x"})
        self.assertEqual(r, {})

    def test_future_date_is_not_stale(self):
        r = self.check({"f.md": runbook("- Last updated: 2027-01-01")})
        self.assertEqual(r["f.md"]["status"], "ok")

    def test_not_fresh_names(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "old.md").write_text(runbook("- Last updated: 2026-01-01"), encoding="utf-8")
            (Path(d) / "new.md").write_text(runbook("- Last updated: 2026-12-01"), encoding="utf-8")
            self.assertEqual(freshness.not_fresh(TODAY, Path(d)), {"old.md"})

    def test_planted_stale_runbooks_are_found(self):
        """The two runbooks documented in data/NOTES.md as intentionally stale."""
        self.assertTrue({"relay-dlq-growth.md", "gatewayd-certificate-expiry.md"} <= freshness.not_fresh(TODAY))


if __name__ == "__main__":
    unittest.main()
