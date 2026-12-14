#!/usr/bin/env python3
"""
test_replay.py — assertions for deterministic PoC replay + evidence.

What these prove:
  1. both request forms parse (absolute-URL and origin-form+Host)
  2. a missing Host on an origin-form line is rejected (no silent guess)
  3. expectations parse from frontmatter and from an '## Expected' block
  4. verdict logic: all-pass=CONFIRMED, any-fail=FAILED, none=INCONCLUSIVE
  5. the evidence record carries stable SHA-256 hashes + a UTC timestamp

The sender is injected, so no network is used. Run: python3 engine/test_replay.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay  # noqa: E402


class ParseTests(unittest.TestCase):
    def test_absolute_url_form(self):
        r = replay.parse_http_request("GET https://api.test/u/42 HTTP/1.1\nAccept: */*")
        self.assertEqual(r["method"], "GET")
        self.assertEqual(r["url"], "https://api.test/u/42")
        self.assertIsNone(r["body"])

    def test_origin_form_with_host_and_body(self):
        raw = 'POST /login HTTP/1.1\nHost: app.test\n\n{"u":"admin"}'
        r = replay.parse_http_request(raw)
        self.assertEqual(r["url"], "https://app.test/login")
        self.assertEqual(r["body"], '{"u":"admin"}')

    def test_x_scheme_downgrade(self):
        r = replay.parse_http_request("GET /x HTTP/1.1\nHost: h.test\nX-Scheme: http")
        self.assertEqual(r["url"], "http://h.test/x")

    def test_origin_form_without_host_rejected(self):
        with self.assertRaises(ValueError):
            replay.parse_http_request("GET /x HTTP/1.1\nAccept: */*")


class ExpectationTests(unittest.TestCase):
    def test_frontmatter_expectations(self):
        text = ('expect-status: 200\nexpect-contains: "admin@corp.com"\n'
                'expect-absent: "Access Denied"\nexpect-header: "Set-Cookie: session"\n')
        kinds = {e["kind"] for e in replay.parse_expectations(text)}
        self.assertEqual(kinds, {"status", "body_contains", "body_absent", "header"})

    def test_fenced_expected_block(self):
        kinds = {e["kind"] for e in replay.parse_expectations(
            "## Expected\nstatus 2xx\ncontains token\n")}
        self.assertEqual(kinds, {"status", "body_contains"})


class VerdictTests(unittest.TestCase):
    def setUp(self):
        self.req = replay.parse_http_request("GET https://api.test/u HTTP/1.1")
        self.exps = [{"kind": "status", "value": 200},
                     {"kind": "body_contains", "value": "admin@corp.com"}]

    def test_all_pass_confirmed(self):
        resp = {"status": 200, "headers": {}, "body": "hi admin@corp.com"}
        res = replay.run_replay(self.req, self.exps, lambda _r: resp)
        self.assertEqual(res["verdict"], "CONFIRMED")

    def test_any_fail_failed(self):
        resp = {"status": 403, "headers": {}, "body": "Access Denied"}
        res = replay.run_replay(self.req, self.exps, lambda _r: resp)
        self.assertEqual(res["verdict"], "FAILED")

    def test_no_expectations_inconclusive(self):
        resp = {"status": 200, "headers": {}, "body": "x"}
        res = replay.run_replay(self.req, [], lambda _r: resp)
        self.assertEqual(res["verdict"], "INCONCLUSIVE")


class EvidenceTests(unittest.TestCase):
    def test_hashes_and_timestamp(self):
        req = replay.parse_http_request("GET https://api.test/u HTTP/1.1")
        resp = {"status": 200, "headers": {}, "body": "ok"}
        res = replay.run_replay(req, [{"kind": "status", "value": 200}], lambda _r: resp)
        ev = replay.make_evidence(req, res)
        self.assertEqual(len(ev["request_sha256"]), 64)
        self.assertEqual(len(ev["response_sha256"]), 64)
        self.assertTrue(ev["replayed_at"].endswith("+00:00"))
        # stable hash for the same request
        self.assertEqual(replay.make_evidence(req, res)["request_sha256"], ev["request_sha256"])


class SelfCheck(unittest.TestCase):
    def test_module_selfcheck(self):
        replay._demo()


if __name__ == "__main__":
    unittest.main()
