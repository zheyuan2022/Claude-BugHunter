#!/usr/bin/env python3
"""
test_retest.py — assertions for the replay-driven retest / closure loop.

What these prove:
  1. a reproducing PoC (CONFIRMED) REOPENS — it is never silently closed
  2. a non-reproducing PoC (FAILED) closes as CLOSED_FIXED
  3. an inconclusive replay parks the finding as RETEST_PENDING
  4. evidence hashes survive into the audit trail
  5. the summary fix-rate counts only verified-fixed findings

Run: python3 engine/test_retest.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import retest  # noqa: E402


class RetestLoopTests(unittest.TestCase):
    def setUp(self):
        self.led = retest.new_ledger()
        retest.register(self.led, "idor-001", {"title": "IDOR", "severity": "High",
                                               "asset": "api.test"})

    def test_confirmed_reopens(self):
        rec = retest.apply_retest(self.led, "idor-001", "CONFIRMED")
        self.assertEqual(rec["status"], retest.REOPENED)

    def test_failed_closes_fixed(self):
        rec = retest.apply_retest(self.led, "idor-001", "FAILED")
        self.assertEqual(rec["status"], retest.CLOSED_FIXED)

    def test_inconclusive_parks(self):
        rec = retest.apply_retest(self.led, "idor-001", "INCONCLUSIVE")
        self.assertEqual(rec["status"], retest.RETEST_PENDING)

    def test_unknown_verdict_raises(self):
        with self.assertRaises(ValueError):
            retest.apply_retest(self.led, "idor-001", "MAYBE")

    def test_evidence_in_audit_trail(self):
        ev = {"replayed_at": "2026-12-14T00:00:00+00:00", "request_sha256": "a" * 64,
              "response_sha256": "b" * 64, "response_status": 403}
        rec = retest.apply_retest(self.led, "idor-001", "FAILED", ev)
        self.assertEqual(rec["history"][-1]["evidence"]["response_sha256"], "b" * 64)

    def test_fix_rate(self):
        retest.register(self.led, "ssrf-002", {"asset": "app.test"})
        retest.apply_retest(self.led, "idor-001", "FAILED")      # fixed
        retest.apply_retest(self.led, "ssrf-002", "CONFIRMED")   # reopened
        s = retest.summary(self.led)
        self.assertEqual(s["closed_fixed"], 1)
        self.assertEqual(s["reopened"], 1)
        self.assertEqual(s["fix_rate_pct"], 50.0)

    def test_run_against_unregistered_auto_registers(self):
        retest.apply_retest(self.led, "new-9", "FAILED")
        self.assertEqual(self.led["findings"]["new-9"]["status"], retest.CLOSED_FIXED)

    def test_report_renders(self):
        retest.apply_retest(self.led, "idor-001", "CONFIRMED")
        report = retest.render_report(self.led)
        self.assertIn("Retest & closure report", report)
        self.assertIn("REOPENED", report)
        self.assertIn("Audit trail", report)

    def test_module_selfcheck(self):
        retest._demo()


if __name__ == "__main__":
    unittest.main()
