#!/usr/bin/env python3
"""
test_coverage.py — assertions for the recall-facing coverage matrix.

What these prove:
  1. a discovered-but-untested cell is BLANK, not silently absent
  2. a confirmed finding outranks a plain 'clean' on the same cell
  3. per-class / overall coverage percentages are computed from real cells
  4. the rendered report names the untested backlog (the recall gap)

Run: python3 engine/test_coverage.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import coverage  # noqa: E402


def _state():
    return {
        "name": "demo",
        "surface": [
            {"url": "https://a.test/u", "vuln_class": "idor"},
            {"url": "https://a.test/s", "vuln_class": "ssrf"},
            {"url": "https://a.test/x", "vuln_class": "xss"},
            {"url": "https://b.test/u", "vuln_class": "idor"},
        ],
        "coverage_by_item": {
            "https://a.test/u||idor": {"verdict": "clean"},
            "https://a.test/s||ssrf": {"verdict": "blocked", "note": "egress filtered"},
        },
        "confirmed": [{"url": "https://a.test/u", "vuln_class": "idor"}],
    }


class CoverageMatrixTests(unittest.TestCase):
    def test_blank_cell_is_recorded_not_absent(self):
        m = coverage.build_matrix(_state())
        self.assertEqual(m["cells"][("a.test", "xss")], "")
        self.assertEqual(m["cells"][("b.test", "idor")], "")

    def test_finding_outranks_clean(self):
        m = coverage.build_matrix(_state())
        self.assertEqual(m["cells"][("a.test", "idor")], "finding")

    def test_blocked_is_not_tested(self):
        stats = coverage.coverage_stats(_state())
        self.assertEqual(stats["total_cells"], 4)
        self.assertEqual(stats["tested_cells"], 1)  # only the finding
        self.assertEqual(stats["per_class"]["ssrf"]["pct"], 0.0)

    def test_report_names_backlog(self):
        report = coverage.render_matrix(_state())
        self.assertIn("Untested backlog", report)
        self.assertIn("xss", report)
        self.assertIn("not** evidence of absence", report)

    def test_empty_surface_does_not_crash(self):
        self.assertIn("run recon/hunt first", coverage.render_matrix({"surface": []}))

    def test_module_selfcheck(self):
        coverage._demo()  # the module's own assertions


if __name__ == "__main__":
    unittest.main()
