"""Locks for the sentiment ranker. Research signals, not a profit claim."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "code"
sys.path.insert(0, str(CODE))

from sentiment.frames import labels_frame  # noqa: E402
from sentiment.lexicon import DEFAULT_LEXICON, Lexicon  # noqa: E402
from sentiment.pipeline import roll, run  # noqa: E402
from sentiment.records import NewsItem, PricePoint, Seat, SymbolScore  # noqa: E402
from sentiment.rank import decide  # noqa: E402
from sentiment.spec import MAX_ROUND_TRIP_BPS  # noqa: E402

AS_OF = datetime(2026, 12, 16, 21, 0, tzinfo=timezone.utc)
WEDNESDAY = date(2026, 12, 16)


def item(
    item_id: str,
    text: str,
    symbol: str | None = "AAA",
    *,
    symbols: tuple[str, ...] | None = None,
    relevance: float = 100,
    source: str = "wire",
    received_at: datetime | None = None,
    precision: str = "timestamp",
) -> NewsItem:
    return NewsItem(
        item_id=item_id,
        received_at=received_at or AS_OF,
        text=text,
        symbols=symbols if symbols is not None else (() if symbol is None else (symbol,)),
        relevance=relevance,
        source=source,
        precision=precision,
    )


def four(word: str) -> str:
    return " ".join([word] * 4)


def seats_with_gaps() -> list[Seat]:
    return [
        Seat("A", "AL", "AU"),
        Seat("B", "BL", "BU"),
        Seat("C", "CL", "CU"),
        Seat("D", "DL", "DU"),
        Seat("E", "EL", "EU"),
    ]


def scored_book(gaps: list[float]) -> dict[str, SymbolScore]:
    """Leader is +gap/2 and underdog is -gap/2, so the absolute gap is the argument."""
    scores: dict[str, SymbolScore] = {}
    for seat, gap in zip(seats_with_gaps(), gaps, strict=True):
        scores[seat.leader] = SymbolScore(gap / 2, 1.0)
        scores[seat.underdog] = SymbolScore(-gap / 2, 1.0)
    return scores


class LexiconTests(unittest.TestCase):
    def test_negation_flips_the_next_word(self) -> None:
        signed, hits = DEFAULT_LEXICON.polarity("did not beat")
        self.assertEqual(hits, 1)
        self.assertEqual(signed, -1.0)

    def test_hyphenated_writeoff_is_negative(self) -> None:
        signed, _hits = DEFAULT_LEXICON.polarity("a write-off")
        self.assertLess(signed, 0)

    def test_overlapping_lists_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            Lexicon(frozenset({"loss"}), frozenset({"loss"}))


class ScoreTests(unittest.TestCase):
    def test_one_day_old_story_has_half_the_weight(self) -> None:
        fresh = item("fresh", four("profit"), received_at=AS_OF)
        aged = item(
            "aged",
            four("loss"),
            received_at=AS_OF - timedelta(days=1),
        )
        result = run([fresh, aged], [Seat("Only", "AAA", "BBB")], as_of=AS_OF)
        leader = result.labels[0]
        self.assertAlmostEqual(leader.score, 1 / 3)
        self.assertAlmostEqual(leader.evidence, 1.5)

    def test_future_story_is_invisible(self) -> None:
        stories = [
            item("now", four("profit")),
            item("later", four("loss"), received_at=AS_OF + timedelta(seconds=1)),
        ]
        result = run(stories, [Seat("Only", "AAA", "BBB")], as_of=AS_OF)
        self.assertEqual(result.labels[0].score, 1.0)
        self.assertEqual(result.accepted, 1)

    def test_thin_evidence_stays_missing(self) -> None:
        story = item("thin", "profit", relevance=75)
        result = run([story], [Seat("Only", "AAA", "BBB")], as_of=AS_OF)
        self.assertIsNone(result.labels[0].score)

    def test_republisher_weighs_half_a_wire(self) -> None:
        wire = item("wire", four("profit"), source="wire")
        copy = item("copy", four("loss"), source="republisher")
        result = run([wire, copy], [Seat("Only", "AAA", "BBB")], as_of=AS_OF)
        self.assertAlmostEqual(result.labels[0].score, 1 / 3)

    def test_social_filing_date_and_two_tickers_are_refused(self) -> None:
        stories = [
            item("social", four("profit"), source="social"),
            item("dated", four("profit"), precision="date"),
            item("both", four("profit"), symbols=("AAA", "BBB")),
            item("weak", four("profit"), relevance=74),
        ]
        result = run(stories, [Seat("Only", "AAA", "BBB")], as_of=AS_OF)
        reasons = dict(result.refusals)
        self.assertEqual(reasons["social_not_in_fundamental_score"], 1)
        self.assertEqual(reasons["date_only"], 1)
        self.assertEqual(reasons["ambiguous_symbol"], 1)
        self.assertEqual(reasons["low_relevance"], 1)
        self.assertEqual(result.accepted, 0)

    def test_repeat_headline_keeps_the_earlier_copy(self) -> None:
        text = "the company reported a profit and raised its dividend"
        first = item("first", text, received_at=AS_OF - timedelta(days=1))
        second = item("second", text, received_at=AS_OF)
        result = run([second, first], [Seat("Only", "AAA", "BBB")], as_of=AS_OF)
        self.assertEqual(dict(result.refusals)["duplicate_story"], 1)
        self.assertEqual(result.accepted, 1)


class RankTests(unittest.TestCase):
    def test_only_the_widest_gap_is_labeled_and_a_two_name_zscore_is_not_used(self) -> None:
        labels = decide(
            seats_with_gaps(),
            scored_book([2.0, 1.0, 0.4, 0.2, 0.1]),
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        by_symbol = {label.symbol: label for label in labels}
        self.assertEqual(by_symbol["AL"].label, "buy")
        self.assertEqual(by_symbol["AU"].label, "sell")
        self.assertEqual(by_symbol["AL"].reasons, ("entry",))
        for symbol in ("BL", "BU", "CL", "CU", "DL", "DU", "EL", "EU"):
            self.assertEqual(by_symbol[symbol].label, "hold")
            self.assertEqual(by_symbol[symbol].reasons, ("outside_tail",))

    def test_one_sided_news_is_not_a_sell(self) -> None:
        seats = seats_with_gaps() + [Seat("F", "FL", "FU")]
        scores = scored_book([2.0, 1.0, 0.4, 0.2, 0.1])
        scores["FL"] = SymbolScore(0.05, 1.0)
        scores["FU"] = SymbolScore(-0.05, 1.0)
        scores["AU"] = SymbolScore(None, 0.0)
        labels = decide(
            seats,
            scores,
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        by_symbol = {label.symbol: label for label in labels}
        self.assertEqual(by_symbol["AL"].label, "hold")
        self.assertEqual(by_symbol["AU"].reasons, ("no_bilateral_evidence",))
        self.assertEqual(by_symbol["BL"].label, "buy")
        self.assertEqual(by_symbol["BU"].label, "sell")

    def test_flip_passes_through_hold_and_a_smaller_gap_can_continue(self) -> None:
        seats = seats_with_gaps()
        first = decide(
            seats,
            scored_book([2.0, 1.0, 0.4, 0.2, 0.1]),
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        prior = {label.symbol: label.label for label in first}
        continued = decide(
            seats,
            scored_book([0.5, 1.0, 0.4, 0.2, 0.1]),
            as_of=AS_OF,
            prior_labels=prior,
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        by_symbol = {label.symbol: label for label in continued}
        self.assertEqual(by_symbol["AL"].label, "buy")
        self.assertEqual(by_symbol["AL"].reasons, ("continue",))
        flipped = decide(
            seats,
            scored_book([2.0, 1.0, 0.4, 0.2, 0.1]),
            as_of=AS_OF,
            prior_labels={"AL": "sell", "AU": "buy"},
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        flipped_book = {label.symbol: label for label in flipped}
        self.assertEqual(flipped_book["AL"].label, "hold")
        self.assertEqual(flipped_book["AL"].reasons, ("pass_through_hold",))

    def test_gap_through_the_median_exits(self) -> None:
        prior = {"AL": "buy", "AU": "sell"}
        labels = decide(
            seats_with_gaps(),
            scored_book([0.3, 1.0, 0.4, 0.2, 0.1]),
            as_of=AS_OF,
            prior_labels=prior,
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        by_symbol = {label.symbol: label for label in labels}
        self.assertEqual(by_symbol["AL"].reasons, ("exited_through_median",))
        self.assertEqual(by_symbol["BL"].label, "buy")

    def test_earnings_cost_and_a_runup_force_the_whole_pair_to_hold(self) -> None:
        seats = seats_with_gaps()
        scores = scored_book([2.0, 1.0, 0.4, 0.2, 0.1])
        earnings = decide(
            seats,
            scores,
            as_of=AS_OF,
            prior_labels={},
            earnings={"AL": WEDNESDAY},
            prices=[],
            round_trip_bps=None,
        )
        self.assertEqual(earnings[0].reasons, ("earnings_blackout",))
        self.assertEqual(earnings[1].label, "hold")
        costly = decide(
            seats,
            scores,
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[],
            round_trip_bps={"AU": MAX_ROUND_TRIP_BPS},
        )
        self.assertEqual(costly[0].reasons, ("round_trip_cost",))
        ran = decide(
            seats,
            scores,
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[
                PricePoint("AL", AS_OF - timedelta(days=7), 100),
                PricePoint("AL", AS_OF, 102),
            ],
            round_trip_bps=None,
        )
        self.assertEqual(ran[0].reasons, ("price_already_ran",))
        decline = decide(
            seats,
            scores,
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[
                PricePoint("AU", AS_OF - timedelta(days=7), 100),
                PricePoint("AU", AS_OF, 90),
            ],
            round_trip_bps=None,
        )
        self.assertEqual(decline[0].label, "buy")
        self.assertEqual(decline[1].label, "sell")

    def test_equal_gaps_break_on_evidence_then_sector_name(self) -> None:
        seats = seats_with_gaps()
        scores = {}
        evidence = {"A": 1.0, "B": 5.0, "C": 3.0, "D": 2.0, "E": 4.0}
        for seat in seats:
            mass = evidence[seat.sector]
            scores[seat.leader] = SymbolScore(0.5, mass)
            scores[seat.underdog] = SymbolScore(-0.5, mass)
        labels = decide(
            seats,
            scores,
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        by_symbol = {label.symbol: label.label for label in labels}
        self.assertEqual(by_symbol["BL"], "buy")
        self.assertEqual(by_symbol["AL"], "hold")

    def test_a_runup_under_two_percent_does_not_veto(self) -> None:
        labels = decide(
            seats_with_gaps(),
            scored_book([2.0, 1.0, 0.4, 0.2, 0.1]),
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[
                PricePoint("AL", AS_OF - timedelta(days=7), 100),
                PricePoint("AL", AS_OF, 101.9),
            ],
            round_trip_bps=None,
        )
        self.assertEqual(labels[0].label, "buy")

    def test_four_pairs_never_open_a_tail(self) -> None:
        seats = seats_with_gaps()[:4]
        scores = scored_book([2.0, 1.0, 0.4, 0.2, 0.1])
        labels = decide(
            seats,
            {symbol: scores[symbol] for seat in seats for symbol in (seat.leader, seat.underdog)},
            as_of=AS_OF,
            prior_labels={},
            earnings={},
            prices=[],
            round_trip_bps=None,
        )
        self.assertTrue(all(label.label == "hold" for label in labels))
        self.assertTrue(all(label.reasons == ("cross_section_too_small",) for label in labels))


class SessionTests(unittest.TestCase):
    def test_open_and_close_stay_withheld_even_on_a_fresh_wire(self) -> None:
        story = item("fresh", four("profit"))
        result = run(
            [story],
            [Seat("Only", "AAA", "BBB")],
            as_of=AS_OF,
            prices=[PricePoint("AAA", AS_OF, 100), PricePoint("AAA", AS_OF, 100)],
        )
        self.assertEqual(result.session.action, "withhold")
        self.assertTrue(result.session.monitor)

    def test_roll_carries_labels_into_the_next_clock(self) -> None:
        stories = []
        for seat, relevance in zip(seats_with_gaps(), (100, 90, 85, 80, 75), strict=True):
            stories.append(item(seat.leader, four("profit"), seat.leader, relevance=relevance))
            stories.append(item(seat.underdog, four("loss"), seat.underdog, relevance=relevance))
        weeks = roll(stories, seats_with_gaps(), [AS_OF, AS_OF + timedelta(hours=1)])
        self.assertEqual(weeks[0].labels[0].label, "buy")
        self.assertEqual(weeks[1].labels[0].reasons, ("continue",))


class UniverseTests(unittest.TestCase):
    def test_current_seats_hold_when_there_is_no_news(self) -> None:
        payload = json.loads((ROOT / "data" / "universe" / "seats.json").read_text(encoding="utf-8"))
        seats = [
            Seat(row["sector"], row["leader"]["symbol"], row["underdog"]["symbol"])
            for row in payload["fields"]
        ]
        result = run([], seats, as_of=AS_OF)
        self.assertEqual(len(result.labels), len(seats) * 2)
        self.assertTrue(all(label.label == "hold" for label in result.labels))

    def test_cli_prints_withhold(self) -> None:
        bundle = {
            "as_of": "2026-12-16T21:00:00Z",
            "seats": [{"sector": "Only", "leader": "AAA", "underdog": "BBB"}],
            "items": [
                {
                    "item_id": "n1",
                    "received_at": "2026-12-16T21:00:00Z",
                    "text": "profit profit profit profit",
                    "symbols": ["AAA"],
                    "relevance": 100,
                    "source": "wire",
                }
            ],
        }
        path = ROOT / "tests" / "sentiment" / "_bundle.json"
        path.write_text(json.dumps(bundle), encoding="utf-8")
        try:
            completed = subprocess.run(
                [sys.executable, "-m", "sentiment", str(path), "--json"],
                cwd=CODE,
                capture_output=True,
                text=True,
                check=False,
            )
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["session"]["action"], "withhold")
        self.assertEqual(payload["labels"][0]["score"], 1.0)

    def test_run_builds_a_pandas_frame(self) -> None:
        result = run(
            [item("n1", four("profit"), "AL"), item("n2", four("loss"), "AU")],
            [Seat("A", "AL", "AU")],
            as_of=AS_OF,
        )
        frame = labels_frame(result)
        self.assertEqual(list(frame["symbol"]), ["AL", "AU"])
        self.assertEqual(frame.loc[0, "label"], "hold")
        self.assertEqual(frame.loc[0, "session_action"], "withhold")
        self.assertAlmostEqual(float(frame.loc[0, "score"]), 1.0)
