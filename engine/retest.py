#!/usr/bin/env python3
"""
retest.py — close the loop: verify a reported finding was actually fixed.

Bug-bounty tooling stops at "submitted". A pentest / assessment deliverable is
not done until each finding has a disposition: fixed-and-verified, still-open,
or needs-manual-recheck. The honest way to decide that is not to ask the client
"did you fix it?" but to **replay the original PoC** and read the verdict:

    original PoC still CONFIRMED  -> fix FAILED, finding REOPENED
    original PoC now FAILED       -> no longer reproduces, CLOSED_FIXED
    INCONCLUSIVE                  -> RETEST_PENDING (a human must look)

So retest is replay-driven: the same assertions that proved the bug now prove
the fix. Every transition is timestamped and keeps the replay evidence hash, so
the retest history is auditable end to end.

Pure functions over a ledger dict (JSON-serialisable), no network here — the
caller supplies the replay verdict (from replay.run_replay / make_evidence).
Run `python3 engine/retest.py` for the self-check.
"""
from __future__ import annotations

from datetime import datetime, timezone

# Lifecycle states.
OPEN = "OPEN"                   # reported, not yet retested
RETEST_PENDING = "RETEST_PENDING"  # retest ran but was inconclusive
CLOSED_FIXED = "CLOSED_FIXED"   # retest proves it no longer reproduces
REOPENED = "REOPENED"           # retest proves it still reproduces -> fix failed

STATES = {OPEN, RETEST_PENDING, CLOSED_FIXED, REOPENED}
# Terminal-for-reporting = CLOSED_FIXED. Everything else is still owed work.
OUTSTANDING = {OPEN, RETEST_PENDING, REOPENED}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_ledger() -> dict:
    return {"schema_version": "1.0", "findings": {}}


def register(ledger: dict, finding_id: str, meta: dict | None = None) -> dict:
    """Add a reported finding in the OPEN state (idempotent on finding_id)."""
    if not finding_id:
        raise ValueError("finding_id is required")
    findings = ledger.setdefault("findings", {})
    if finding_id not in findings:
        findings[finding_id] = {
            "id": finding_id,
            "title": (meta or {}).get("title", finding_id),
            "severity": (meta or {}).get("severity", ""),
            "asset": (meta or {}).get("asset", ""),
            "status": OPEN,
            "reported_at": _now(),
            "history": [{"ts": _now(), "event": "registered", "status": OPEN}],
        }
    return findings[finding_id]


# How a replay verdict maps onto the next lifecycle state.
_VERDICT_TO_STATE = {
    "CONFIRMED": REOPENED,       # still exploitable -> the fix did not work
    "FAILED": CLOSED_FIXED,      # original PoC no longer reproduces -> fixed
    "INCONCLUSIVE": RETEST_PENDING,
}


def apply_retest(ledger: dict, finding_id: str, replay_verdict: str,
                 evidence: dict | None = None) -> dict:
    """Transition a finding based on a replay verdict. Returns the finding record.

    The mapping is deliberately pessimistic for the client's safety: a still-
    reproducing PoC REOPENS (never silently closes), and an inconclusive replay
    parks the finding as RETEST_PENDING rather than guessing."""
    findings = ledger.setdefault("findings", {})
    if finding_id not in findings:
        register(ledger, finding_id)
    rec = findings[finding_id]
    if replay_verdict not in _VERDICT_TO_STATE:
        raise ValueError(f"unknown replay verdict {replay_verdict!r}; "
                         f"expected one of {sorted(_VERDICT_TO_STATE)}")
    new_state = _VERDICT_TO_STATE[replay_verdict]
    rec["status"] = new_state
    entry = {"ts": _now(), "event": "retest", "replay_verdict": replay_verdict,
             "status": new_state}
    if evidence:
        # Keep only the chain-of-custody fields, not the whole response body.
        entry["evidence"] = {
            "replayed_at": evidence.get("replayed_at"),
            "request_sha256": evidence.get("request_sha256"),
            "response_sha256": evidence.get("response_sha256"),
            "response_status": evidence.get("response_status"),
        }
    rec.setdefault("history", []).append(entry)
    rec["last_retest_at"] = entry["ts"]
    return rec


def summary(ledger: dict) -> dict:
    counts = {s: 0 for s in STATES}
    for rec in ledger.get("findings", {}).values():
        counts[rec.get("status", OPEN)] = counts.get(rec.get("status", OPEN), 0) + 1
    total = sum(counts.values())
    closed = counts[CLOSED_FIXED]
    return {
        "total": total,
        "closed_fixed": closed,
        "outstanding": sum(counts[s] for s in OUTSTANDING),
        "reopened": counts[REOPENED],
        "by_state": counts,
        "fix_rate_pct": round(100.0 * closed / total, 1) if total else 0.0,
    }


_BADGE = {OPEN: "🔴 OPEN", RETEST_PENDING: "🟡 RETEST PENDING",
          CLOSED_FIXED: "🟢 CLOSED (fixed)", REOPENED: "🟠 REOPENED (fix failed)"}


def render_report(ledger: dict) -> str:
    """Markdown retest / closure report — the client-facing 'what got fixed' table."""
    s = summary(ledger)
    out = ["# Retest & closure report", "",
           f"_Findings: **{s['total']}** · verified-fixed: **{s['closed_fixed']}** · "
           f"still outstanding: **{s['outstanding']}** · "
           f"fix rate: **{s['fix_rate_pct']}%**_", ""]
    if s["reopened"]:
        out += [f"> ⚠️ **{s['reopened']} finding(s) REOPENED** — the PoC still reproduces "
                "after the reported fix. These are not resolved.", ""]
    if not ledger.get("findings"):
        out.append("_No findings registered yet._")
        return "\n".join(out) + "\n"

    out += ["| Finding | Severity | Asset | Status | Last retest |",
            "|---|---|---|---|---|"]
    for rec in sorted(ledger["findings"].values(),
                      key=lambda r: (r.get("status") != REOPENED, r.get("id", ""))):
        out.append(f"| {rec.get('title', rec['id'])} | {rec.get('severity', '')} | "
                   f"`{rec.get('asset', '')}` | {_BADGE.get(rec.get('status'), rec.get('status'))} | "
                   f"{rec.get('last_retest_at', '—')} |")
    out += ["", "## Audit trail", ""]
    for rec in sorted(ledger["findings"].values(), key=lambda r: r.get("id", "")):
        out.append(f"### {rec.get('title', rec['id'])} — {_BADGE.get(rec.get('status'))}")
        for h in rec.get("history", []):
            v = f" (replay: {h['replay_verdict']})" if h.get("replay_verdict") else ""
            ev = h.get("evidence", {})
            sha = f" · resp `{ev['response_sha256'][:12]}…`" if ev.get("response_sha256") else ""
            out.append(f"- `{h['ts']}` {h['event']} → {h['status']}{v}{sha}")
        out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Self-check — run: python3 engine/retest.py
# --------------------------------------------------------------------------
def _demo():
    led = new_ledger()
    register(led, "idor-001", {"title": "IDOR on /users", "severity": "High", "asset": "api.test"})
    register(led, "ssrf-002", {"title": "SSRF via next=", "severity": "Critical", "asset": "app.test"})
    register(led, "xss-003", {"title": "Reflected XSS", "severity": "Medium", "asset": "www.test"})

    assert summary(led)["total"] == 3
    assert summary(led)["outstanding"] == 3  # all OPEN
    assert register(led, "idor-001")["status"] == OPEN  # idempotent

    # retest with evidence: FAILED replay => fixed and closed
    ev = {"replayed_at": "2026-12-14T00:00:00+00:00", "request_sha256": "a" * 64,
          "response_sha256": "b" * 64, "response_status": 403}
    r = apply_retest(led, "idor-001", "FAILED", ev)
    assert r["status"] == CLOSED_FIXED
    assert r["history"][-1]["evidence"]["response_sha256"] == "b" * 64

    # retest: still reproduces => REOPENED, never silently closed
    r2 = apply_retest(led, "ssrf-002", "CONFIRMED")
    assert r2["status"] == REOPENED

    # retest: inconclusive => parked for a human
    r3 = apply_retest(led, "xss-003", "INCONCLUSIVE")
    assert r3["status"] == RETEST_PENDING

    s = summary(led)
    assert s["closed_fixed"] == 1 and s["reopened"] == 1
    assert s["outstanding"] == 2  # reopened + pending
    assert s["fix_rate_pct"] == 33.3

    # unknown verdict rejected
    try:
        apply_retest(led, "idor-001", "MAYBE")
        assert False, "unknown verdict must raise"
    except ValueError:
        pass

    report = render_report(led)
    assert "Retest & closure report" in report
    assert "REOPENED" in report and "CLOSED (fixed)" in report
    assert "Audit trail" in report

    # retest against an unregistered id auto-registers then transitions
    apply_retest(led, "new-009", "FAILED")
    assert led["findings"]["new-009"]["status"] == CLOSED_FIXED

    print("retest.py: all assertions pass")


if __name__ == "__main__":
    _demo()
