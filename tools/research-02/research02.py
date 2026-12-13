"""DP-RESEARCH-02 deterministic cohort and metric helpers.

This module is offline-only. It never reads production Shadow state, never
contacts a VPS and never writes to the prototype's data directories.

Money fields use Decimal. Probabilities use float only for statistical scores.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import re
from typing import Any, Iterable

STUDY = "DP-RESEARCH-02"
FROZEN_LEGACY_ROWS = 531
EXPLORATORY_END_ROW = 571
COHORT_START_ROW = 572
TARGET_UNIQUE_WINDOWS = 40
WINDOW_HOURS = 24
SIDE_VALUES = {"Up", "Down"}
SLUG_RE = re.compile(r"^btc-updown-5m-\d+$")
CALIBRATION_BINS = ((0.50, 0.60), (0.60, 0.70), (0.70, 0.80), (0.80, 0.90), (0.90, 1.00))
P_FAIR_SEMANTICS = "selected_side"
# Source: crates/core/src/shadow.rs, the Up/Down candidate loop stores the
# selected label's probability in the signal record. The ledger p_fair is
# therefore P(selected Side), not a fixed P(UP). The underlying model returns
# P(UP) in strategy_late::compute_twap_fair_up_prob_with_floor.
P_FAIR_SEMANTICS_EVIDENCE = (
    "crates/core/src/shadow.rs:4955-4967 stores eval.p_fair_up for Up and "
    "1.0 - eval.p_fair_up for Down; crates/core/src/strategy_late.rs:1740,1794 "
    "documents compute_twap_fair_up_prob_with_floor as P_fair(Up)."
)


def utc_ms(text: str) -> int:
    """Parse an ISO-8601 UTC timestamp into epoch milliseconds."""
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp must include UTC offset")
    return int(dt.astimezone(timezone.utc).timestamp() * 1000)


def utc_date(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def prefix_sha256(raw: bytes, rows: int) -> str:
    """SHA256 of the first `rows` non-empty JSONL lines, joined with LF."""
    lines = raw.splitlines()
    if len(lines) < rows:
        raise ValueError(f"need {rows} lines, found {len(lines)}")
    return hashlib.sha256(b"\n".join(lines[:rows]) + b"\n").hexdigest().upper()


def read_jsonl(path: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Read JSONL preserving physical row numbers and parse failures."""
    records: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    with open(path, "rb") as fh:
        for row, raw in enumerate(fh.read().splitlines(), start=1):
            if not raw.strip():
                errors.append({"ledger_row": row, "reason": "blank_line"})
                continue
            try:
                obj = json.loads(raw)
            except Exception as exc:  # noqa: BLE001 - audit must retain the row
                errors.append({"ledger_row": row, "reason": f"json_parse: {exc}"})
                continue
            if not isinstance(obj, dict):
                errors.append({"ledger_row": row, "reason": "not_an_object"})
                continue
            obj["_ledger_row"] = row
            records.append(obj)
    return records, errors


def _signal_ms(rec: dict[str, Any]) -> int | None:
    try:
        value = int(rec["signal_ts_ms"])
    except (KeyError, TypeError, ValueError):
        return None
    return value


def _valid_slug(slug: Any) -> bool:
    return isinstance(slug, str) and bool(SLUG_RE.match(slug))


def _side(rec: dict[str, Any]) -> str | None:
    value = rec.get("side")
    return value if value in SIDE_VALUES else None


def _track(rec: dict[str, Any], delay: str) -> dict[str, Any]:
    tracks = rec.get("tracks")
    return tracks.get(delay, {}) if isinstance(tracks, dict) else {}


def _status(rec: dict[str, Any], delay: str) -> str:
    return str(_track(rec, delay).get("status", "missing"))


def select_prospective(
    records: Iterable[dict[str, Any]],
    t0_ms: int,
    t1_ms: int,
) -> dict[str, Any]:
    """Select the preregistered cohort from parsed records.

    Rules: row >= 572, T0 <= signal < T1, valid slug and side, first valid
    record per slug; pending, no_match, unhealthy and stale are retained.
    """
    if t1_ms <= t0_ms:
        raise ValueError("t1 must be after t0")
    candidates: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    for rec in records:
        row = int(rec.get("_ledger_row", 0))
        if row <= EXPLORATORY_END_ROW:
            audit.append({"ledger_row": row, "reason": "in_frozen_exploratory_or_legacy"})
            continue
        ms = _signal_ms(rec)
        if ms is None:
            audit.append({"ledger_row": row, "reason": "invalid_signal_ts"})
            continue
        if ms < t0_ms:
            audit.append({"ledger_row": row, "reason": "before_t0"})
            continue
        if ms >= t1_ms:
            audit.append({"ledger_row": row, "reason": "at_or_after_t1"})
            continue
        if not _valid_slug(rec.get("slug")):
            audit.append({"ledger_row": row, "reason": "invalid_slug"})
            continue
        if _side(rec) is None:
            audit.append({"ledger_row": row, "reason": "invalid_side"})
            continue
        if rec.get("is_fixture") or rec.get("fixture"):
            audit.append({"ledger_row": row, "reason": "fixture_excluded"})
            continue
        candidates.append(rec)

    primary: list[dict[str, Any]] = []
    seen: dict[str, int] = {}
    for rec in candidates:
        slug = rec["slug"]
        if slug in seen:
            audit.append(
                {
                    "ledger_row": rec["_ledger_row"],
                    "reason": "duplicate_slug",
                    "slug": slug,
                    "primary_row": seen[slug],
                }
            )
            continue
        seen[slug] = int(rec["_ledger_row"])
        primary.append(rec)

    for rec in primary:
        if not rec.get("settled") or rec.get("winner") not in SIDE_VALUES:
            audit.append({"ledger_row": rec["_ledger_row"], "reason": "pending_retained"})
        for delay in ("250ms", "1000ms"):
            st = _status(rec, delay)
            if st != "filled":
                audit.append(
                    {
                        "ledger_row": rec["_ledger_row"],
                        "reason": f"track_{delay}_{st}_retained",
                    }
                )
    return {
        "candidates": candidates,
        "primary": primary,
        "audit": audit,
        "unique_slugs": len(primary),
        "duplicate_rows": sum(1 for a in audit if a["reason"] == "duplicate_slug"),
    }


def wilson_95(wins: int, n: int) -> list[float] | None:
    if n <= 0:
        return None
    # Standard Wilson score interval with z = 1.959963984540054.
    z = 1.959963984540054
    p = wins / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / denom
    return [max(0.0, centre - half), min(1.0, centre + half)]


def market_mid(rec: dict[str, Any]) -> Decimal | None:
    """True midpoint only when both real bid and ask exist; no fabrication."""
    bid = rec.get("best_bid")
    ask = rec.get("best_ask")
    if bid in (None, "") or ask in (None, ""):
        return None
    try:
        b, a = Decimal(str(bid)), Decimal(str(ask))
    except Exception:  # noqa: BLE001 - invalid quote is audit data
        return None
    if not (Decimal(0) <= b <= Decimal(1) and Decimal(0) <= a <= Decimal(1)):
        return None
    if b > a:
        return None
    return (b + a) / Decimal(2)


def p_side(rec: dict[str, Any], semantics: str = P_FAIR_SEMANTICS) -> float | None:
    """Selected-Side probability, refusing to score unknown semantics."""
    if semantics != P_FAIR_SEMANTICS:
        return None
    try:
        p = float(rec["p_fair"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (0.0 <= p <= 1.0):
        return None
    return p


def ptb_differences(rec: dict[str, Any]) -> dict[str, Decimal | None]:
    """Keep both PTB definitions separate; never substitute one for the other."""
    try:
        ptb = Decimal(str(rec["official_price_to_beat"]))
    except Exception:  # noqa: BLE001
        ptb = None
    try:
        local = Decimal(str(rec["local_t0"]))
    except Exception:  # noqa: BLE001
        local = None
    try:
        model = Decimal(str(rec["t0_usd"]))
    except Exception:  # noqa: BLE001
        model = None
    return {
        "official_ptb_minus_local_t0": (ptb - local) if ptb is not None and local is not None else None,
        "official_ptb_minus_t0_usd": (ptb - model) if ptb is not None and model is not None else None,
    }


def paired_pnl(rec: dict[str, Any]) -> dict[str, Decimal | None]:
    """Paired 250 ms / 1000 ms PnL; missing status is not a zero trade."""
    out: dict[str, Decimal | None] = {}
    for delay in ("250ms", "1000ms"):
        tr = _track(rec, delay)
        if tr.get("status") != "filled":
            out[delay] = None
        else:
            try:
                out[delay] = Decimal(str(tr["net_pnl_usdc"])) if tr.get("net_pnl_usdc") not in (None, "") else None
            except Exception:  # noqa: BLE001
                out[delay] = None
    if out["250ms"] is None or out["1000ms"] is None:
        out["delta_250_minus_1000"] = None
    else:
        out["delta_250_minus_1000"] = out["250ms"] - out["1000ms"]
    return out


def summarize(primary: list[dict[str, Any]], audit: list[dict[str, Any]]) -> dict[str, Any]:
    settled = [r for r in primary if r.get("settled") and r.get("winner") in SIDE_VALUES]
    pending = [r for r in primary if r not in settled]
    wins = sum(1 for r in settled if r.get("side") == r.get("winner"))
    losses = len(settled) - wins
    dates: dict[str, list[int]] = {}
    for r in primary:
        ms = _signal_ms(r)
        if ms is not None:
            key = utc_date(ms)
            dates.setdefault(key, []).append(1)
    return {
        "decisions": len(primary),
        "unique_slugs": len({r.get("slug") for r in primary}),
        "settled": len(settled),
        "pending": len(pending),
        "wins": wins,
        "losses": losses,
        "hit_rate": (wins / len(settled)) if settled else None,
        "wilson_95": wilson_95(wins, len(settled)) if settled else None,
        "utc_dates": {k: len(v) for k, v in sorted(dates.items())},
        "independent_utc_dates": len(dates),
        "audit_counts": {},
        "status_counts": {
            "250ms": {},
            "1000ms": {},
        },
    }


def cohort_status(decisions: int, now_ms: int, t1_ms: int) -> str:
    if now_ms < t1_ms:
        return "OBSERVING"
    if decisions == 0:
        return "NO_NEW_COHORT"
    if decisions < TARGET_UNIQUE_WINDOWS:
        return "INSUFFICIENT SAMPLE"
    return "READY_FOR_ANALYSIS"


def is_before_t1(ms: int, t1_ms: int) -> bool:
    return ms < t1_ms


EXPECTED_LEDGER_SHA256 = "275ADE9727336A6F9235E00C45AAFF263764095B3E7C71F7719C9631F4F9B344"
EXPECTED_LEGACY_SHA256 = "04F9DF0DEC9B792E2A84F47255A54BFB06A71FF7627CAAD1BB50DB4BFC53C9DC"
EXPECTED_SAMPLE_SHA256 = "D1158E8CA92331E75093ACDD892099D203F2AA728694E65C1394D49FCFF15D9C"


def build_status(path: str, t0_ms: int, t1_ms: int, now_ms: int, source_label: str) -> dict[str, Any]:
    with open(path, "rb") as fh:
        raw = fh.read()
    lines = raw.splitlines()
    row_count = len(lines)
    ledger_sha = hashlib.sha256(raw).hexdigest().upper()
    legacy_sha = prefix_sha256(raw, FROZEN_LEGACY_ROWS)
    sample_sha = hashlib.sha256(b"\n".join(lines[531:571]) + b"\n").hexdigest().upper()
    records, parse_errors = read_jsonl(path)
    new_records = [r for r in records if int(r.get("_ledger_row", 0)) > EXPLORATORY_END_ROW]
    selection = select_prospective(records, t0_ms, t1_ms)
    summary = summarize(selection["primary"], selection["audit"])
    audit_counts: dict[str, int] = {}
    for item in selection["audit"]:
        key = str(item["reason"])
        audit_counts[key] = audit_counts.get(key, 0) + 1
    summary["audit_counts"] = audit_counts
    summary["status_counts"]["250ms"] = {
        st: sum(1 for r in selection["primary"] if _status(r, "250ms") == st)
        for st in sorted({_status(r, "250ms") for r in selection["primary"]})
    }
    summary["status_counts"]["1000ms"] = {
        st: sum(1 for r in selection["primary"] if _status(r, "1000ms") == st)
        for st in sorted({_status(r, "1000ms") for r in selection["primary"]})
    }
    summary["market_mid_coverage"] = {
        "available": sum(1 for r in selection["primary"] if market_mid(r) is not None),
        "missing": sum(1 for r in selection["primary"] if market_mid(r) is None),
    }
    summary["p_fair_calibration"] = {
        "semantics": P_FAIR_SEMANTICS,
        "status": "READY" if selection["primary"] else "NO_COHORT",
    }
    status = cohort_status(len(selection["primary"]), now_ms, t1_ms)
    if status == "OBSERVING" and not new_records:
        status = "WAITING_FOR_NEW_COHORT"
    return {
        "study": STUDY,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_data": {
            "label": source_label,
            "rows": row_count,
            "bytes": len(raw),
            "sha256": ledger_sha,
        },
        "baseline": {
            "freeze_rows": [1, EXPLORATORY_END_ROW],
            "legacy_prefix_sha256": legacy_sha,
            "legacy_prefix_expected": EXPECTED_LEGACY_SHA256,
            "legacy_prefix_match": legacy_sha == EXPECTED_LEGACY_SHA256,
            "exploratory_sample_sha256": sample_sha,
            "exploratory_sample_expected": EXPECTED_SAMPLE_SHA256,
            "exploratory_sample_match": sample_sha == EXPECTED_SAMPLE_SHA256,
            "exploratory_cohort": "rows 532-571; EXPLORATORY / NOT OUT-OF-SAMPLE",
            "new_rows_after_571": len(new_records),
        },
        "preregistration": {
            "t0_utc": "2026-12-13T07:03:07Z",
            "t1_utc": "2026-12-14T07:03:07Z",
            "window_hours": WINDOW_HOURS,
            "target_unique_windows": TARGET_UNIQUE_WINDOWS,
        },
        "cohort": summary,
        "status": status,
        "parse_errors": parse_errors,
        "p_fair_semantics_evidence": P_FAIR_SEMANTICS_EVIDENCE,
        "fixtures": "none; this status run uses only the local offline ledger",
    }


if __name__ == "__main__":
    import argparse
    import json as _json
    import sys

    parser = argparse.ArgumentParser(description="DP-RESEARCH-02 offline status")
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--t0", default="2026-12-13T07:03:07Z")
    parser.add_argument("--t1", default="2026-12-14T07:03:07Z")
    parser.add_argument("--now", default=None)
    parser.add_argument("--source-label", default="%TEMP%/dp10c/shadow_trades.jsonl")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    now_ms = utc_ms(args.now) if args.now else int(datetime.now(timezone.utc).timestamp() * 1000)
    result = build_status(args.ledger, utc_ms(args.t0), utc_ms(args.t1), now_ms, args.source_label)
    text = _json.dumps(result, ensure_ascii=False, indent=2, default=str)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    else:
        sys.stdout.write(text + "\n")

