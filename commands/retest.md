---
name: retest
description: "Close the loop: track reported findings and verify they were actually fixed by replaying the original PoC. CONFIRMED => REOPENED (fix failed), FAILED => CLOSED_FIXED, INCONCLUSIVE => RETEST_PENDING. Deterministic backing is `cbh retest <action>` (engine/retest.py, replay-driven). Produces the client-facing retest/closure report with an audit trail. Usage: /retest run <finding.md> | /retest report"
---

# /retest

Bug-bounty tooling stops at "submitted". An assessment deliverable is not done
until each finding has a disposition: fixed-and-verified, still-open, or
needs-manual-recheck. The honest way to decide that is not to ask "did you fix
it?" — it is to **replay the original PoC** and read the verdict.

## What This Does

A finding's lifecycle, driven by replay:

| Replay verdict | Transition | Meaning |
|---|---|---|
| CONFIRMED | → **REOPENED** | PoC still reproduces — the fix did **not** work |
| FAILED | → **CLOSED_FIXED** | PoC no longer reproduces — verified fixed |
| INCONCLUSIVE | → **RETEST_PENDING** | a human must look |

The same assertions that proved the bug now prove the fix. Every transition is
timestamped and keeps the replay evidence hash, so the retest history is
auditable end to end. The mapping is deliberately pessimistic: a reproducing PoC
**reopens**, never silently closes.

> Deterministic backing: `cbh retest <action>` (`engine/retest.py`), which reuses
> `engine/replay.py` for the actual verdict.

## Usage

```
cbh retest register findings/idor-001.md      # add a reported finding (OPEN)
cbh retest run      findings/idor-001.md       # replay its PoC, auto-transition
cbh retest report   --out RETEST.md            # client-facing closure report
```

`run` reads the request block + `expect-*` lines from the finding (same format
as `/replay`) and reads the finding id from an `id:` frontmatter line (else the
filename stem). The ledger defaults to `./retest.json` (override with `--ledger`).

## When To Use

- After a client / program reports a fix, to verify it objectively.
- At the end of an engagement, to render the disposition of every finding.
- Any time "resolved" needs proof, not a status field.

> Pairs with `/report --platform pentest`, whose Retest section this fills in.
