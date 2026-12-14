---
name: coverage
description: "Show the recall-facing coverage matrix for an engagement — which (host x vuln_class) cells were actually tested, and which are blank. Deterministic backing is `cbh coverage <engagement>` (engine/coverage.py, reads state.json). Turns 'what did I find' into 'what did I NOT check', so missing recall is visible instead of assumed. Usage: /coverage <engagement-dir>"
---

# /coverage

Make the **negative space** of an engagement explicit. A list of findings
silently implies everything else was checked and clean — the most dangerous
default a pentest / assessment deliverable can have. This command answers the
question one step earlier: *which cells did I actually test?*

## What This Does

1. Reads the engagement ledger at `<engagement>/state.json` (surface items +
   `coverage_by_item` verdicts, written during hunt/validate).
2. Builds a **host x vuln_class matrix** — each cell is `F` (finding), `ok`
   (clean), `n/a`, `oos`, `BLK` (blocked) or `·` (never tested).
3. Computes per-class and overall coverage percentages.
4. Lists the **untested backlog** — the recall gaps straight from the ledger.

> Deterministic backing: `cbh coverage <engagement>` (`engine/coverage.py`).
> It builds on `engine/closure.py`, which stays the source of truth for the
> hard close-clean gate.

## Usage

```
/coverage engagements/acme
cbh coverage engagements/acme --out COVERAGE.md
```

`cbh coverage` exits non-zero (3) while any discovered cell is still untested —
usable as a CI gate so a report is never shipped with silent recall gaps.

## When To Use

- Before writing the final report, to decide what caveats must ship.
- Mid-engagement, to see which classes you have not yet tried on each host.
- Any time a "findings-only" summary risks implying full coverage.

> Absence of a finding is **not** evidence of absence of a vulnerability.
> This command is how you say so, backed by the ledger.
