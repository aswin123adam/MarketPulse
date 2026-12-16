"""Offline checks for the MP-001 method. No network."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

from marketpulse.analysis import clock_match, evaluate_profile, judge  # noqa: E402
from marketpulse.experiment import ProtocolError, run_replay, write_fixture  # noqa: E402
from marketpulse.model import Bar, parse_binance_pages, parse_coinbase_pages  # noqa: E402
from marketpulse.profiles import PROFILES  # noqa: E402
from marketpulse.signals import action_of, momentum_by_epoch  # noqa: E402
from marketpulse.stats import binomial_sf_ge, wilson_interval  # noqa: E402


def utc(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=timezone.utc)


def bars_from_closes(source: str, interval: str, start: datetime, step: int, closes: list[float]) -> list[Bar]:
    origin = int(start.timestamp())
    built = []
    for index, close in enumerate(closes):
        built.append(Bar(source, interval, origin + index * step, close, close, close, close, 1.0))
    return built


def clean_quality() -> dict:
    return {"invalid_rate": 0.0, "off_grid_rate": 0.0, "conflict_rate": 0.0}


def passing_metrics(**overrides) -> dict:
    metrics = {
        "n_bars_binance": 100,
        "n_bars_coinbase": 100,
        "binance_quality": clean_quality(),
        "coinbase_quality": clean_quality(),
        "n_expected_buckets": 100,
        "match_rate": 1.0,
        "n_return_pairs": 100,
        "return_correlation": 0.99,
        "n_decisions": 100,
        "sign_agreement": 0.9,
        "sign_p_value": 1e-6,
    }
    metrics.update(overrides)
    return metrics


def three_profiles(**overrides) -> dict:
    return {name: passing_metrics(**overrides) for name in ("day_trade", "cfd", "long_hold")}


def passing_custom(**overrides) -> dict:
    custom = {"n": 40, "disagreement_rate": 0.30}
    custom.update(overrides)
    return custom


class SignalTests(unittest.TestCase):
    def test_actions_follow_the_profile_rules(self) -> None:
        self.assertEqual(action_of(0.02, 0.01, True), "long")
        self.assertEqual(action_of(-0.03, 0.02, True), "short")
        self.assertEqual(action_of(-0.50, 0.05, False), "flat")
        self.assertEqual(action_of(0.004, 0.01, True), "flat")

    def test_momentum_does_not_jump_a_gap(self) -> None:
        step = 3600
        start = utc(2026, 9, 1)
        origin = int(start.timestamp())
        series = [
            Bar("binance", "1h", origin, 10, 10, 10, 10, 1),
            Bar("binance", "1h", origin + 2 * step, 12, 12, 12, 12, 1),
        ]
        self.assertEqual(momentum_by_epoch(series, 1, step), {})
        self.assertAlmostEqual(momentum_by_epoch(series, 2, step)[origin + 2 * step], 0.2)

    def test_binomial_and_wilson_known_values(self) -> None:
        self.assertAlmostEqual(binomial_sf_ge(9, 10), 11 / 1024)
        low, high = wilson_interval(80, 100)
        self.assertGreater(low, 0.70)
        self.assertLess(high, 0.88)
        self.assertLess(low, 0.80)
        self.assertGreater(high, 0.80)


class ParserTests(unittest.TestCase):
    def test_binance_and_coinbase_rows_share_a_clock(self) -> None:
        start = utc(2026, 9, 1)
        epoch = int(start.timestamp())
        as_of = start + timedelta(hours=1)
        binance_page = [[
            epoch * 1000,
            "100",
            "110",
            "90",
            "105",
            "2",
            (epoch + 3600) * 1000 - 1,
            "0",
            1,
            "0",
            "0",
            "0",
        ], [
            (epoch + 3600) * 1000,
            "105",
            "111",
            "100",
            "108",
            "1",
            (epoch + 7200) * 1000 - 1,
            "0",
            1,
            "0",
            "0",
            "0",
        ]]
        coinbase_page = [[epoch, 90, 110, 100, 105, 2]]
        binance_bars, binance_stats = parse_binance_pages([binance_page], "1h", as_of)
        coinbase_bars, _stats = parse_coinbase_pages([coinbase_page], "1h", as_of)
        self.assertEqual(len(binance_bars), 1)
        self.assertEqual(binance_stats["unclosed"], 1)
        self.assertEqual(binance_bars[0].close, 105)
        self.assertEqual(binance_bars[0].epoch, coinbase_bars[0].epoch)
        self.assertEqual(coinbase_bars[0].low, 90)
        self.assertEqual(coinbase_bars[0].high, 110)

    def test_duplicate_conflict_keeps_the_first_close(self) -> None:
        start = utc(2026, 9, 1)
        epoch = int(start.timestamp())
        as_of = start + timedelta(hours=2)
        first = [[epoch * 1000, "10", "10", "10", "10", "1", 0, "0", 0, "0", "0", "0"]]
        second = [[epoch * 1000, "10", "12", "10", "12", "1", 0, "0", 0, "0", "0", "0"]]
        bars, stats = parse_binance_pages([first, second], "1h", as_of)
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0].close, 10)
        self.assertEqual(stats["duplicates"], 1)
        self.assertEqual(stats["conflicts"], 1)

    def test_off_grid_bar_is_dropped(self) -> None:
        start = utc(2026, 9, 1, 0) + timedelta(minutes=5)
        epoch = int(start.timestamp())
        as_of = start + timedelta(hours=2)
        page = [[epoch * 1000, "10", "10", "10", "10", "1", 0, "0", 0, "0", "0", "0"]]
        bars, stats = parse_binance_pages([page], "1h", as_of)
        self.assertEqual(bars, [])
        self.assertEqual(stats["off_grid"], 1)


class EvaluationTests(unittest.TestCase):
    def test_clock_match_counts_a_missing_bucket(self) -> None:
        start = utc(2026, 9, 1)
        step = 3600
        left = bars_from_closes("binance", "1h", start, step, [1, 1, 1])
        right = bars_from_closes("coinbase", "1h", start, step, [1, 1, 1])
        right = [right[0], right[2]]
        matched = clock_match(left, right, step)
        self.assertEqual(matched["n_expected_buckets"], 3)
        self.assertEqual(matched["n_aligned"], 2)
        self.assertAlmostEqual(matched["match_rate"], 2 / 3)

    def test_identical_uptrend_agrees(self) -> None:
        start = utc(2026, 9, 1)
        closes = [100.0 + index for index in range(100)]
        left = bars_from_closes("binance", "1h", start, 3600, closes)
        right = bars_from_closes("coinbase", "1h", start, 3600, closes)
        metrics, rows = evaluate_profile(
            PROFILES["day_trade"], left, right, clean_quality(), clean_quality()
        )
        self.assertEqual(metrics["n_decisions"], 76)
        self.assertAlmostEqual(metrics["match_rate"], 1)
        self.assertAlmostEqual(metrics["return_correlation"], 1)
        self.assertEqual(metrics["sign_agreement"], 1)
        self.assertTrue(all(row["action_binance"] == "long" for row in rows))
        self.assertLess(metrics["sign_p_value"], 0.05 / 3)

    def test_long_hold_decline_stays_flat(self) -> None:
        start = utc(2026, 9, 1)
        closes = [200.0 - index for index in range(50)]
        left = bars_from_closes("binance", "1d", start, 86400, closes)
        right = bars_from_closes("coinbase", "1d", start, 86400, closes)
        _metrics, rows = evaluate_profile(
            PROFILES["long_hold"], left, right, clean_quality(), clean_quality()
        )
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(row["action_binance"] == "flat" for row in rows))
        self.assertTrue(all(row["sign_binance"] == "negative" for row in rows))

    def test_day_trade_decline_goes_short(self) -> None:
        start = utc(2026, 9, 1)
        closes = [200.0 - index for index in range(100)]
        left = bars_from_closes("binance", "1h", start, 3600, closes)
        right = bars_from_closes("coinbase", "1h", start, 3600, closes)
        _metrics, rows = evaluate_profile(
            PROFILES["day_trade"], left, right, clean_quality(), clean_quality()
        )
        self.assertTrue(all(row["action_binance"] == "short" for row in rows))


class VerdictTests(unittest.TestCase):
    def test_support_when_every_locked_check_passes(self) -> None:
        verdict = judge(three_profiles(), passing_custom())
        self.assertEqual(verdict["unification"], "support")
        self.assertEqual(verdict["signal_stability"], "support")
        self.assertEqual(verdict["customization"], "support")
        self.assertEqual(verdict["reasons"], ["All pre-registered checks passed."])

    def test_low_sign_agreement_weakens_only_the_signal_claim(self) -> None:
        profiles = three_profiles()
        profiles["cfd"] = passing_metrics(sign_agreement=0.4, sign_p_value=0.8)
        verdict = judge(profiles, passing_custom())
        self.assertEqual(verdict["unification"], "support")
        self.assertEqual(verdict["signal_stability"], "weaken")
        self.assertEqual(verdict["customization"], "support")

    def test_short_sample_blocks_the_signal_claim(self) -> None:
        profiles = three_profiles(n_decisions=10)
        verdict = judge(profiles, passing_custom())
        self.assertEqual(verdict["unification"], "support")
        self.assertEqual(verdict["signal_stability"], "inconclusive")

    def test_poor_clock_match_weakens_unification_and_blocks_the_signal(self) -> None:
        profiles = three_profiles(match_rate=0.5)
        verdict = judge(profiles, passing_custom())
        self.assertEqual(verdict["unification"], "weaken")
        self.assertEqual(verdict["signal_stability"], "inconclusive")

    def test_disagreement_outside_the_band_weakens_customization(self) -> None:
        verdict = judge(three_profiles(), passing_custom(disagreement_rate=0.05))
        self.assertEqual(verdict["customization"], "weaken")
        self.assertEqual(verdict["unification"], "support")


class ReplayTests(unittest.TestCase):
    def _payloads(self) -> tuple[datetime, dict]:
        start = utc(2026, 9, 1)
        payloads = {}
        as_of = start
        for interval, step in (("1h", 3600), ("6h", 21600), ("1d", 86400)):
            closes = [100.0 + index for index in range(40)]
            origin = int(start.timestamp())
            binance_rows = []
            coinbase_rows = []
            for index, close in enumerate(closes):
                epoch = origin + index * step
                binance_rows.append(
                    [epoch * 1000, str(close), str(close), str(close), str(close), "1", 0, "0", 0, "0", "0", "0"]
                )
                coinbase_rows.append([epoch, close, close, close, close, 1.0])
            payloads[("binance", interval)] = [binance_rows]
            payloads[("coinbase", interval)] = [coinbase_rows]
            as_of = start + timedelta(seconds=40 * step)
        return as_of, payloads

    def test_replay_repeats_the_same_verdict(self) -> None:
        as_of, payloads = self._payloads()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write_fixture(directory, as_of, payloads, requests=[])
            first = run_replay(directory)
            second = run_replay(directory)
        self.assertEqual(first["verdicts"]["unification"], second["verdicts"]["unification"])
        self.assertEqual(first["verdicts"]["signal_stability"], second["verdicts"]["signal_stability"])
        self.assertEqual(first["verdicts"]["customization"], second["verdicts"]["customization"])
        self.assertEqual(
            first["profiles"]["day_trade"]["sign_agreement"],
            second["profiles"]["day_trade"]["sign_agreement"],
        )
        self.assertEqual(first["mode"], "replay")

    def test_replay_refuses_a_changed_pass_rule(self) -> None:
        as_of, payloads = self._payloads()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write_fixture(directory, as_of, payloads, requests=[])
            manifest_path = directory / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["criteria"]["match_rate_min"] = 0.5
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ProtocolError):
                run_replay(directory)


if __name__ == "__main__":
    unittest.main()
