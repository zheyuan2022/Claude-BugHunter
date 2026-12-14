#!/usr/bin/env python3
"""
replay.py — deterministic PoC replay + assertion, so "it works" is proven, not claimed.

The 7-Question Gate asks the operator to *show* a real request (Q1) and *prove*
impact beyond "technically possible" (Q6). Today that is a human pasting a curl
line and eyeballing the response. This module makes the proof mechanical and
auditable:

  1. Read a raw HTTP request (.http file, or curl copied from Burp / DevTools).
  2. Replay it (optionally through Burp / an explicit proxy).
  3. Assert the response against explicit expectations (status / body-contains /
     body-absent / header), each one a named PASS or FAIL — never a vibe.
  4. Emit an evidence record: SHA-256 of the sent request and received response,
     a UTC timestamp, and the per-assertion verdict. That is the chain-of-custody
     artifact an auditable assessment (not just a bounty submission) needs.

A finding is CONFIRMED only when every assertion passes. "Delivered a 200" is
never, by itself, success — you must name what a success response contains.

Pure/stdlib. The sender is injectable, so the whole decision path is unit-tested
with no network. Run `python3 engine/replay.py` for the self-check.
"""
from __future__ import annotations

import hashlib
import json
import re
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone

_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")


# ============================================================
# Parse a raw HTTP request (.http / Burp "copy as request" style)
# ============================================================
def parse_http_request(text: str) -> dict:
    """Parse a raw request block into {method, url, headers, body}.

    Accepts either an absolute-URL request line:
        POST https://api.test/v1/users/42 HTTP/1.1
    or an origin-form line plus a Host header:
        POST /v1/users/42 HTTP/1.1
        Host: api.test

    The scheme defaults to https unless an `X-Scheme: http` header is given or
    the absolute URL says otherwise — production targets are https by default.
    """
    text = text.lstrip("﻿").replace("\r\n", "\n")
    # split head / body on the first blank line
    if "\n\n" in text:
        head, body = text.split("\n\n", 1)
    else:
        head, body = text, ""
    lines = [ln for ln in head.split("\n") if ln.strip() != ""]
    if not lines:
        raise ValueError("empty request")

    m = re.match(r"^\s*([A-Z]+)\s+(\S+)(?:\s+HTTP/[\d.]+)?\s*$", lines[0])
    if not m:
        raise ValueError(f"not a request line: {lines[0]!r}")
    method, target = m.group(1), m.group(2)
    if method not in _METHODS:
        raise ValueError(f"unsupported method {method!r}")

    headers: dict[str, str] = {}
    for ln in lines[1:]:
        if ":" not in ln:
            raise ValueError(f"malformed header line: {ln!r}")
        k, _, v = ln.partition(":")
        headers[k.strip()] = v.strip()

    scheme_hint = headers.pop("X-Scheme", "").strip().lower() or "https"
    if re.match(r"(?i)^[a-z][a-z0-9+.-]*://", target):
        url = target
    else:
        host = headers.get("Host") or headers.get("host")
        if not host:
            raise ValueError("origin-form request line needs a Host header")
        if not target.startswith("/"):
            target = "/" + target
        url = f"{scheme_hint}://{host}{target}"

    body = body if body != "" else None
    return {"method": method, "url": url, "headers": headers, "body": body}


# ============================================================
# Expectations — explicit, named assertions
# ============================================================
# An expectation is a dict {kind, value, [name]}. Supported kinds:
#   status        value = int or "2xx"/"3xx"/"4xx"/"5xx"
#   body_contains value = substring that MUST appear (case-insensitive)
#   body_absent   value = substring that must NOT appear
#   header        value = "Name: substring" the response header must contain
def _status_matches(code: int, want) -> bool:
    if isinstance(want, int):
        return code == want
    w = str(want).lower().strip()
    if re.fullmatch(r"[1-5]xx", w):
        return str(code).startswith(w[0])
    if w.isdigit():
        return code == int(w)
    return False


def check_expectation(resp: dict, exp: dict) -> dict:
    """Return {name, kind, ok, detail} for one expectation against a response."""
    kind = exp.get("kind")
    value = exp.get("value")
    name = exp.get("name") or f"{kind}={value}"
    body = resp.get("body") or ""
    ok = False
    detail = ""
    if kind == "status":
        ok = _status_matches(resp.get("status", 0), value)
        detail = f"got {resp.get('status')}"
    elif kind == "body_contains":
        ok = str(value).lower() in body.lower()
        detail = "present" if ok else "NOT found in body"
    elif kind == "body_absent":
        ok = str(value).lower() not in body.lower()
        detail = "absent" if ok else "UNEXPECTEDLY present"
    elif kind == "header":
        hv = str(value)
        hname, _, want = hv.partition(":")
        got = {k.lower(): v for k, v in (resp.get("headers") or {}).items()}.get(hname.strip().lower(), "")
        ok = want.strip().lower() in got.lower() if want.strip() else bool(got)
        detail = f"{hname.strip()}: {got!r}"
    else:
        detail = f"unknown expectation kind {kind!r}"
    return {"name": name, "kind": kind, "ok": ok, "detail": detail}


def parse_expectations(text: str) -> list[dict]:
    """Pull expectations from a finding file. Two forms are accepted:

      Frontmatter / inline lines:
        expect-status: 200
        expect-contains: "admin@corp.com"
        expect-absent: "Access Denied"
        expect-header: "Set-Cookie: session"

      or a fenced block:
        ## Expected
        status 200
        contains admin@corp.com
    """
    exps: list[dict] = []
    for m in re.finditer(r"(?im)^\s*expect-(status|contains|absent|header)\s*:\s*(.+?)\s*$", text):
        kind = {"status": "status", "contains": "body_contains",
                "absent": "body_absent", "header": "header"}[m.group(1).lower()]
        val = m.group(2).strip().strip('"').strip("'")
        if kind == "status" and val.isdigit():
            val = int(val)
        exps.append({"kind": kind, "value": val})
    # fenced "## Expected" block, one assertion per line
    block = re.search(r"(?ims)^##+\s*expected\b[^\n]*\n(.*?)(?=^#{1,6}\s|\Z)", text)
    if block:
        for ln in block.group(1).splitlines():
            ln = ln.strip().lstrip("-*• ").strip()
            w = re.match(r"(?i)^(status|contains|absent|header)\s+(.+)$", ln)
            if not w:
                continue
            kind = {"status": "status", "contains": "body_contains",
                    "absent": "body_absent", "header": "header"}[w.group(1).lower()]
            val = w.group(2).strip().strip('"').strip("'")
            if kind == "status" and val.isdigit():
                val = int(val)
            exps.append({"kind": kind, "value": val})
    return exps


# ============================================================
# Replay + verdict
# ============================================================
def run_replay(request: dict, expectations: list[dict], send_fn) -> dict:
    """Send `request` via send_fn(request)->response and evaluate expectations.

    send_fn must return {status:int, headers:dict, body:str}. Injecting it keeps
    this decision path testable without a network. A replay with zero
    expectations is INCONCLUSIVE, never a pass — you must say what success means.
    """
    resp = send_fn(request)
    checks = [check_expectation(resp, e) for e in expectations]
    if not expectations:
        verdict = "INCONCLUSIVE"
    elif all(c["ok"] for c in checks):
        verdict = "CONFIRMED"
    else:
        verdict = "FAILED"
    return {"verdict": verdict, "checks": checks, "response": resp}


def send_request(request: dict, timeout: int = 10, proxy: str | None = None,
                 insecure: bool = False) -> dict:
    """Default stdlib sender. Routes through `proxy` if given (e.g. Burp at
    http://127.0.0.1:8080). TLS verification is only disabled on explicit
    `insecure=True` — never silently."""
    body = request.get("body")
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(request["url"], data=data,
                                 method=request.get("method", "GET"))
    for k, v in (request.get("headers") or {}).items():
        if k.lower() == "content-length":
            continue  # let urllib set it from the actual body
        req.add_header(k, v)
    ctx = ssl.create_default_context()
    if insecure:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    handlers = [urllib.request.HTTPSHandler(context=ctx)]
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(req, timeout=timeout) as r:
            return {"status": r.status, "headers": dict(r.headers),
                    "body": r.read().decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as e:
        try:
            body_txt = e.read().decode("utf-8", errors="replace")
        except Exception:
            body_txt = ""
        return {"status": e.code, "headers": dict(e.headers or {}), "body": body_txt}
    except Exception as e:
        return {"status": 0, "headers": {}, "body": f"[replay error] {e}"}


# ============================================================
# Evidence record — chain of custody
# ============================================================
def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="replace")).hexdigest()


def _canonical_request(request: dict) -> str:
    head = f"{request['method']} {request['url']}"
    hdrs = "\n".join(f"{k}: {v}" for k, v in sorted((request.get('headers') or {}).items()))
    body = request.get("body") or ""
    return f"{head}\n{hdrs}\n\n{body}"


def make_evidence(request: dict, result: dict) -> dict:
    """An auditable record: hashes of the exact bytes sent/received, a UTC
    timestamp, and the per-assertion verdict. Store this next to the finding."""
    resp = result["response"]
    resp_blob = f"{resp.get('status')}\n" + \
        "\n".join(f"{k}: {v}" for k, v in sorted((resp.get('headers') or {}).items())) + \
        "\n\n" + (resp.get("body") or "")
    return {
        "replayed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "method": request["method"],
        "url": request["url"],
        "verdict": result["verdict"],
        "request_sha256": _sha256(_canonical_request(request)),
        "response_sha256": _sha256(resp_blob),
        "response_status": resp.get("status"),
        "checks": [{"name": c["name"], "ok": c["ok"], "detail": c["detail"]}
                   for c in result["checks"]],
    }


def render_result(request: dict, result: dict, evidence: dict) -> str:
    glyph = {"CONFIRMED": "✅", "FAILED": "❌", "INCONCLUSIVE": "⚠️"}
    out = [f"# Replay — {evidence['verdict']} {glyph.get(evidence['verdict'], '')}", "",
           f"- **Request:** `{request['method']} {request['url']}`",
           f"- **Response status:** {evidence['response_status']}",
           f"- **Replayed at (UTC):** {evidence['replayed_at']}",
           f"- **Request SHA-256:** `{evidence['request_sha256']}`",
           f"- **Response SHA-256:** `{evidence['response_sha256']}`",
           "", "## Assertions", ""]
    if not result["checks"]:
        out.append("_No expectations were declared — verdict is INCONCLUSIVE. "
                   "Add `expect-status:` / `expect-contains:` to the finding and re-run._")
    for c in result["checks"]:
        mark = "✅" if c["ok"] else "❌"
        out.append(f"- {mark} **{c['name']}** — {c['detail']}")
    out.append("")
    if evidence["verdict"] == "CONFIRMED":
        out.append("> Every assertion passed. This is reproducible proof, not a claim.")
    elif evidence["verdict"] == "FAILED":
        out.append("> One or more assertions failed — do **not** report this as working.")
    else:
        out.append("> Inconclusive — you delivered a request but never said what "
                   "a success response must contain. Declare expectations and re-run.")
    out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Self-check — run: python3 engine/replay.py   (no network)
# --------------------------------------------------------------------------
def _demo():
    # --- parsing: absolute-URL form ---
    r1 = parse_http_request("GET https://api.test/v1/users/42 HTTP/1.1\nAccept: */*")
    assert r1["method"] == "GET" and r1["url"] == "https://api.test/v1/users/42"
    assert r1["headers"]["Accept"] == "*/*" and r1["body"] is None

    # --- parsing: origin-form + Host, body preserved ---
    raw = ("POST /login HTTP/1.1\nHost: app.test\nContent-Type: application/json\n\n"
           '{"u":"admin"}')
    r2 = parse_http_request(raw)
    assert r2["url"] == "https://app.test/login"
    assert r2["body"] == '{"u":"admin"}'

    # X-Scheme downgrade honoured; origin-form without Host rejected
    r3 = parse_http_request("GET /x HTTP/1.1\nHost: h.test\nX-Scheme: http")
    assert r3["url"] == "http://h.test/x"
    try:
        parse_http_request("GET /x HTTP/1.1\nAccept: */*")
        assert False, "missing Host must raise"
    except ValueError:
        pass

    # --- expectations parsing ---
    finding = ('expect-status: 200\nexpect-contains: "admin@corp.com"\n'
               'expect-absent: "Access Denied"\nexpect-header: "Set-Cookie: session"\n')
    exps = parse_expectations(finding)
    kinds = {e["kind"] for e in exps}
    assert kinds == {"status", "body_contains", "body_absent", "header"}
    assert any(e["value"] == 200 for e in exps)

    # fenced block form
    exps2 = parse_expectations("## Expected\nstatus 2xx\ncontains secret_token\n")
    assert {e["kind"] for e in exps2} == {"status", "body_contains"}

    # --- verdict logic with an injected sender (no network) ---
    good_resp = {"status": 200, "headers": {"Set-Cookie": "session=abc; HttpOnly"},
                 "body": "profile of admin@corp.com — welcome"}
    res = run_replay(r1, exps, lambda _req: good_resp)
    assert res["verdict"] == "CONFIRMED", res

    bad_resp = {"status": 403, "headers": {}, "body": "Access Denied"}
    res2 = run_replay(r1, exps, lambda _req: bad_resp)
    assert res2["verdict"] == "FAILED"
    assert any(not c["ok"] for c in res2["checks"])

    # zero expectations is never a silent pass
    res3 = run_replay(r1, [], lambda _req: good_resp)
    assert res3["verdict"] == "INCONCLUSIVE"

    # --- evidence record: hashes present, timestamp present ---
    ev = make_evidence(r1, res)
    assert len(ev["request_sha256"]) == 64 and len(ev["response_sha256"]) == 64
    assert ev["verdict"] == "CONFIRMED" and ev["replayed_at"].endswith("+00:00")
    # same request+response hashes are stable across calls
    assert make_evidence(r1, res)["request_sha256"] == ev["request_sha256"]

    md = render_result(r1, res, ev)
    assert "CONFIRMED" in md and "reproducible proof" in md

    # status class matcher
    assert _status_matches(204, "2xx") and not _status_matches(301, "2xx")

    print("replay.py: all assertions pass")


if __name__ == "__main__":
    _demo()
