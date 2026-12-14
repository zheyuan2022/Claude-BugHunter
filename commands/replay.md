---
name: replay
description: "Deterministically replay a PoC HTTP request and assert the result against explicit expectations (status / body-contains / body-absent / header). Emits an evidence record with request+response SHA-256 and a UTC timestamp. Deterministic backing is `cbh replay <request>` (engine/replay.py). Makes 7-Question-Gate Q1/Q6 mechanical instead of eyeballed. Usage: /replay <request.http> [--expect-status 200] [--expect-contains X]"
---

# /replay

Prove a finding works — don't claim it. The 7-Question Gate asks you to *show* a
real request (Q1) and *prove* impact (Q6). This command makes that proof
mechanical, repeatable and auditable.

## What This Does

1. Reads a raw HTTP request — a `.http` file, or a finding with a fenced
   ` ```http ` block (curl copied from Burp / DevTools works too).
2. Replays it (optionally through Burp with `--burp`, or `--proxy URL`).
3. Asserts the response against **explicit expectations**, each a named PASS or
   FAIL — never a vibe:
   - `expect-status:` / `--expect-status`
   - `expect-contains:` / `--expect-contains`
   - `expect-absent:` / `--expect-absent`
   - `expect-header:` / `--expect-header` (`Name: substring`)
4. Emits an **evidence record**: SHA-256 of the exact bytes sent and received,
   plus a UTC timestamp — the chain-of-custody artifact an assessment needs.

A finding is **CONFIRMED** only when every assertion passes. A delivered 200 is
never, by itself, success — you must name what a success response contains. With
no expectations the verdict is **INCONCLUSIVE**, never a silent pass.

> Deterministic backing: `cbh replay <request>` (`engine/replay.py`).

## Usage

```
/replay findings/idor-001.md --expect-status 200 --expect-contains "admin@corp.com"
cbh replay poc.http --finding findings/idor-001.md --out evidence/idor-001.md
cbh replay poc.http --burp            # route through Burp Proxy
```

Exit codes: `0` CONFIRMED · `2` FAILED · `3` INCONCLUSIVE.

## Authoring a finding for replay

Put the request in a fenced ` ```http ` block and the expectations as inline
`expect-*:` lines (outside the fence). Everything else in the file is ignored:

````
---
id: idor-001
---
## PoC
```http
GET https://api.test/users/1 HTTP/1.1
Authorization: Bearer <low-priv-token>
```
expect-status: 200
expect-contains: "victim@corp.com"
````

> Pairs with `/retest` — the same assertions that prove the bug later prove the
> fix. Apply `evidence-hygiene` before attaching the evidence record anywhere.
