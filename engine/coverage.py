#!/usr/bin/env python3
"""
coverage.py — turn the engagement ledger into a recall-facing coverage matrix.

closure.py answers "did every discovered item get a verdict?" (a hard gate).
This module answers the operator-facing question one step earlier:

    "Which (host x vuln_class) cells did I actually test, and which are blank?"

A list of findings silently implies everything else was checked and clean —
the single most dangerous default in a pentest / assessment deliverable. A
coverage matrix makes the *negative space* explicit, so missing recall (漏報)
is visible instead of assumed. It renders:

  - a host x class matrix (tested / finding / n-a / out-of-scope / BLANK)
  - per-class and per-host coverage percentages
  - the untested + blocked backlog, straight from the ledger

Pure functions over the state dict (same shape state.py / closure.py use), so
it is testable with no agents and no network. Run `python3 engine/coverage.py`
for the self-check.
"""
from __future__ import annotations

from collections import defaultdict

try:  # flat engine/ imports (sys.path has engine/) with a package fallback
    from closure import COVERED, _host, coverage_gaps, evaluate
except ImportError:  # pragma: no cover - only when imported as a package
    from .closure import COVERED, _host, coverage_gaps, evaluate  # type: ignore

try:
    from state import Engagement
except ImportError:  # pragma: no cover
    from .state import Engagement  # type: ignore


# Short glyphs for the matrix cells. BLANK is the one that matters: it is the
# untested cell a findings-only report would hide.
CELL = {
    "finding": "F",
    "clean": "ok",
    "not_applicable": "n/a",
    "out_of_scope": "oos",
    "blocked": "BLK",
    "": "·",  # never discovered for this (host, class) — not owed
}


def _verdict_for(state: dict, item: dict) -> str:
    """The recorded verdict for one surface item, '' if none (never tested)."""
    by_item = state.get("coverage_by_item", {})
    legacy = state.get("coverage", {})
    rec = by_item.get(Engagement._key(item))
    if rec is None:
        host, cls = _host(item["url"]), item.get("vuln_class", "")
        rec = legacy.get(f"{host}|{cls}")
    return (rec or {}).get("verdict", "") or ""


def _finding_cells(state: dict) -> set[tuple[str, str]]:
    """(host, class) pairs that produced a confirmed finding — these outrank a
    plain 'clean' in the matrix even if the ledger also marked them tested."""
    cells = set()
    for f in state.get("confirmed", []):
        url, cls = f.get("url"), f.get("vuln_class", "")
        if url and cls:
            cells.add((_host(url), cls))
    return cells


def build_matrix(state: dict) -> dict:
    """{hosts, classes, cells{(host,class): verdict}} over discovered surface."""
    findings = _finding_cells(state)
    cells: dict[tuple[str, str], str] = {}
    hosts: set[str] = set()
    classes: set[str] = set()
    for item in state.get("surface", []):
        cls = item.get("vuln_class", "")
        if not cls:
            continue
        host = _host(item["url"])
        hosts.add(host)
        classes.add(cls)
        key = (host, cls)
        verdict = "finding" if key in findings else _verdict_for(state, item)
        # Keep the strongest signal if a (host,class) spans several URLs/params:
        # finding > any covered verdict > blocked > blank. Every discovered cell
        # is recorded (blank included) — the blanks are the recall gaps.
        if key not in cells or _rank(verdict) > _rank(cells[key]):
            cells[key] = verdict
    # A finding can exist for a (host,class) that is not itself in surface[].
    for host, cls in findings:
        hosts.add(host)
        classes.add(cls)
        cells[(host, cls)] = "finding"
    return {"hosts": sorted(hosts), "classes": sorted(classes), "cells": cells}


_RANK = {"finding": 5, "clean": 4, "not_applicable": 3, "out_of_scope": 3,
         "blocked": 1, "": 0}


def _rank(verdict: str) -> int:
    return _RANK.get(verdict, 2)


def _is_tested(verdict: str) -> bool:
    return verdict in COVERED or verdict == "finding"


def coverage_stats(state: dict) -> dict:
    """Overall + per-class + per-host coverage ratios. Denominator = discovered
    (host, class) cells; numerator = cells that reached a covering verdict."""
    m = build_matrix(state)
    cells = m["cells"]
    total = len(cells)
    tested = sum(1 for v in cells.values() if _is_tested(v))

    per_class: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # [tested, total]
    per_host: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for (host, cls), v in cells.items():
        per_class[cls][1] += 1
        per_host[host][1] += 1
        if _is_tested(v):
            per_class[cls][0] += 1
            per_host[host][0] += 1

    def pct(num: int, den: int) -> float:
        return round(100.0 * num / den, 1) if den else 0.0

    return {
        "total_cells": total,
        "tested_cells": tested,
        "coverage_pct": pct(tested, total),
        "per_class": {c: {"tested": t, "total": n, "pct": pct(t, n)}
                      for c, (t, n) in sorted(per_class.items())},
        "per_host": {h: {"tested": t, "total": n, "pct": pct(t, n)}
                     for h, (t, n) in sorted(per_host.items())},
    }


def render_matrix(state: dict) -> str:
    """A markdown coverage report: matrix + stats + untested backlog."""
    m = build_matrix(state)
    stats = coverage_stats(state)
    hosts, classes, cells = m["hosts"], m["classes"], m["cells"]

    out = ["# Coverage matrix", "",
           f"_Discovered (host x class) cells: **{stats['total_cells']}** · "
           f"reached a verdict: **{stats['tested_cells']}** · "
           f"coverage: **{stats['coverage_pct']}%**_", ""]

    if not hosts or not classes:
        out.append("No discovered surface with a vuln_class yet — "
                   "run recon/hunt first so the ledger has cells to report.\n")
        return "\n".join(out)

    out += ["Legend: `F` finding · `ok` clean · `n/a` not-applicable · "
            "`oos` out-of-scope · `BLK` blocked · `·` never tested / not owed", ""]

    # Matrix table (classes as rows keeps it readable when hosts are many).
    header = "| vuln_class \\ host | " + " | ".join(f"`{h}`" for h in hosts) + " |"
    sep = "|" + "---|" * (len(hosts) + 1)
    out += [header, sep]
    for cls in classes:
        row = [f"**{cls}**"]
        for host in hosts:
            row.append(CELL.get(cells.get((host, cls), ""), "?"))
        out.append("| " + " | ".join(row) + " |")

    out += ["", "## Coverage by vuln_class", "",
            "| vuln_class | tested / total | coverage |", "|---|---|---|"]
    for cls, s in stats["per_class"].items():
        out.append(f"| {cls} | {s['tested']} / {s['total']} | {s['pct']}% |")

    # Untested + blocked backlog, straight from closure's gap engine.
    gaps = coverage_gaps(state)
    never = [g for g in gaps if g["state"] == "never_tested"]
    blocked = [g for g in gaps if g["state"] == "blocked"]
    out += ["", "## Untested backlog (recall gaps)", ""]
    if not gaps:
        out.append("None — every discovered cell reached a verdict. ✅")
    else:
        if never:
            out.append(f"**Never tested ({len(never)}):**\n")
            for g in never:
                param = f" (param `{g['param']}`)" if g["param"] else ""
                out.append(f"- `{g['host']}` · {g['vuln_class']} · `{g['url']}`{param}")
        if blocked:
            out.append(f"\n**Blocked ({len(blocked)}):**\n")
            for g in blocked:
                note = f" — {g['note']}" if g["note"] else ""
                out.append(f"- `{g['host']}` · {g['vuln_class']} · `{g['url']}`{note}")
        out.append("\n> Absence of a finding above is **not** evidence of absence of a "
                   "vulnerability. These cells were never cleared.")
    out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Self-check — run: python3 engine/coverage.py
# --------------------------------------------------------------------------
def _demo():
    state = {
        "surface": [
            {"url": "https://a.test/u", "vuln_class": "idor"},
            {"url": "https://a.test/s", "vuln_class": "ssrf"},
            {"url": "https://a.test/x", "vuln_class": "xss"},
            {"url": "https://b.test/u", "vuln_class": "idor"},
        ],
        "coverage_by_item": {
            "https://a.test/u||idor": {"verdict": "clean"},
            "https://a.test/s||ssrf": {"verdict": "blocked", "note": "egress filtered"},
            # a.test/xss and b.test/idor never tested
        },
        "confirmed": [{"url": "https://a.test/u", "vuln_class": "idor"}],
    }

    m = build_matrix(state)
    assert m["hosts"] == ["a.test", "b.test"]
    assert m["classes"] == ["idor", "ssrf", "xss"]
    # confirmed finding outranks the 'clean' ledger entry on the same cell
    assert m["cells"][("a.test", "idor")] == "finding"
    assert m["cells"][("a.test", "ssrf")] == "blocked"
    assert m["cells"][("a.test", "xss")] == ""           # discovered, never tested
    assert ("b.test", "idor") in m["cells"] and m["cells"][("b.test", "idor")] == ""

    stats = coverage_stats(state)
    # 4 discovered cells; finding + blank + blank are the tested-vs-not split:
    # tested = idor-finding(1) ; ssrf blocked is NOT covered; 2 blanks untested.
    assert stats["total_cells"] == 4
    assert stats["tested_cells"] == 1
    assert stats["per_class"]["xss"]["pct"] == 0.0
    assert stats["per_class"]["idor"]["tested"] == 1

    report = render_matrix(state)
    assert "Coverage matrix" in report
    assert "Untested backlog" in report
    assert "a.test" in report and "xss" in report
    assert "not** evidence of absence" in report

    # closure stays the source of truth for the gate
    assert not evaluate(state)["clean"]

    # empty surface renders cleanly, not a crash
    assert "run recon/hunt first" in render_matrix({"surface": []})

    print("coverage.py: all assertions pass")


if __name__ == "__main__":
    _demo()
