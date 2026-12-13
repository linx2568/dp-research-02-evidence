import hashlib
import os
import tempfile
import unittest

import research02 as r


T0 = r.utc_ms("2026-12-13T07:03:07Z")
T1 = r.utc_ms("2026-12-14T07:03:07Z")


def rec(row, ts, slug=None, side="Up", winner="Up", settled=True, *,
        t250="filled", t1000="filled", pnl250="0.500000", pnl1000="0.400000",
        **extra):
    obj = {
        "_ledger_row": row,
        "slug": slug or f"btc-updown-5m-{TS_SLUG(ts)}",
        "signal_ts_ms": ts,
        "side": side,
        "winner": winner if settled else None,
        "settled": settled,
        "p_fair": 0.80,
        "official_price_to_beat": "100.000000",
        "local_t0": "99.000000",
        "t0_usd": "98.000000",
        "tracks": {
            "250ms": {"status": t250, "net_pnl_usdc": pnl250 if t250 == "filled" else None},
            "1000ms": {"status": t1000, "net_pnl_usdc": pnl1000 if t1000 == "filled" else None},
        },
    }
    obj.update(extra)
    return obj


def TS_SLUG(ts):
    # Distinct but deterministic slug suffix per signal timestamp.
    return str(ts // 300000)


class Research02Tests(unittest.TestCase):
    def test_frozen_prefix_hash(self):
        raw = b"a\nb\nc\n"
        self.assertEqual(
            r.prefix_sha256(raw, 2),
            hashlib.sha256(b"a\nb\n").hexdigest().upper(),
        )
        with self.assertRaises(ValueError):
            r.prefix_sha256(raw, 4)

    def test_old_exploratory_rows_excluded(self):
        out = r.select_prospective([rec(571, T0 + 1000)], T0, T1)
        self.assertEqual(out["primary"], [])
        self.assertEqual(out["audit"][0]["reason"], "in_frozen_exploratory_or_legacy")

    def test_t0_before_excluded(self):
        out = r.select_prospective([rec(572, T0 - 1)], T0, T1)
        self.assertEqual(out["primary"], [])
        self.assertEqual(out["audit"][0]["reason"], "before_t0")

    def test_t0_after_included(self):
        out = r.select_prospective(
            [rec(572, T0, slug="btc-updown-5m-1"), rec(573, T0 + 1, slug="btc-updown-5m-2")],
            T0, T1,
        )
        self.assertEqual(len(out["primary"]), 2)
        self.assertEqual(out["unique_slugs"], 2)

    def test_t1_boundary_is_exclusive(self):
        out = r.select_prospective(
            [rec(572, T1 - 1, slug="btc-updown-5m-1"), rec(573, T1, slug="btc-updown-5m-2")],
            T0, T1,
        )
        self.assertEqual([x["_ledger_row"] for x in out["primary"]], [572])
        self.assertEqual(out["audit"][0]["reason"], "at_or_after_t1")

    def test_duplicate_slug_not_independent(self):
        a = rec(572, T0 + 1, slug="btc-updown-5m-1")
        b = rec(573, T0 + 2, slug="btc-updown-5m-1")
        out = r.select_prospective([a, b], T0, T1)
        self.assertEqual(len(out["primary"]), 1)
        self.assertEqual(out["unique_slugs"], 1)
        self.assertEqual(out["duplicate_rows"], 1)

    def test_pending_retained_but_out_of_win_denominator(self):
        out = r.select_prospective([rec(572, T0 + 1, settled=False)], T0, T1)
        self.assertEqual(len(out["primary"]), 1)
        summary = r.summarize(out["primary"], out["audit"])
        self.assertEqual(summary["pending"], 1)
        self.assertEqual(summary["settled"], 0)
        self.assertIsNone(summary["hit_rate"])

    def test_no_match_retained_in_direction_denominator(self):
        out = r.select_prospective(
            [rec(572, T0 + 1, t250="no_match", side="Up", winner="Up")], T0, T1
        )
        summary = r.summarize(out["primary"], out["audit"])
        self.assertEqual(summary["decisions"], 1)
        self.assertEqual(summary["settled"], 1)
        self.assertEqual(summary["wins"], 1)

    def test_invalid_bid_ask_has_no_mid(self):
        self.assertIsNone(r.market_mid({"best_bid": None, "best_ask": "0.70"}))
        self.assertIsNone(r.market_mid({"best_bid": "0.60"}))
        self.assertIsNone(r.market_mid({"best_bid": "0.80", "best_ask": "0.60"}))
        self.assertEqual(r.market_mid({"best_bid": "0.60", "best_ask": "0.70"}), r.Decimal("0.65"))

    def test_unknown_p_fair_semantics_refuses_score(self):
        self.assertIsNone(r.p_side({"p_fair": 0.8}, semantics="unknown"))
        self.assertEqual(r.p_side({"p_fair": 0.8}), 0.8)

    def test_two_ptb_differences_stay_separate(self):
        diffs = r.ptb_differences(
            {"official_price_to_beat": "100", "local_t0": "99", "t0_usd": "98"}
        )
        self.assertEqual(diffs["official_ptb_minus_local_t0"], r.Decimal("1"))
        self.assertEqual(diffs["official_ptb_minus_t0_usd"], r.Decimal("2"))

    def test_tracks_do_not_add_independent_decisions(self):
        out = r.select_prospective([rec(572, T0 + 1)], T0, T1)
        summary = r.summarize(out["primary"], out["audit"])
        self.assertEqual(summary["decisions"], 1)
        self.assertEqual(summary["unique_slugs"], 1)
        self.assertEqual(len(out["primary"][0]["tracks"]), 2)

    def test_utc_date_boundary(self):
        self.assertEqual(r.utc_date(T0), "2026-12-13")
        self.assertEqual(r.utc_date(T1 - 1), "2026-12-14")
        self.assertEqual(r.utc_date(T1), "2026-12-14")

    def test_underpowered_and_no_new_cohort_status(self):
        self.assertEqual(r.cohort_status(0, T1, T1), "NO_NEW_COHORT")
        self.assertEqual(r.cohort_status(39, T1, T1), "INSUFFICIENT SAMPLE")
        self.assertEqual(r.cohort_status(40, T1, T1), "READY_FOR_ANALYSIS")
        self.assertEqual(r.cohort_status(0, T0, T1), "OBSERVING")

    def test_fixture_excluded(self):
        out = r.select_prospective([rec(572, T0 + 1, fixture=True)], T0, T1)
        self.assertEqual(out["primary"], [])
        self.assertEqual(out["audit"][0]["reason"], "fixture_excluded")

    def test_parse_failure_retained_as_audit(self):
        with tempfile.NamedTemporaryFile("wb", delete=False, suffix=".jsonl") as fh:
            fh.write(b'{"ok": 1}\nnot-json\n')
            path = fh.name
        try:
            records, errors = r.read_jsonl(path)
            self.assertEqual(len(records), 1)
            self.assertEqual(errors[0]["ledger_row"], 2)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
