"""Finnhub and Twelve Data become the bundle the ranker already scores."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

from collection.bundle import document_from_payloads  # noqa: E402
from collection.finnhub import company_news_frame  # noqa: E402
from collection.twelve import price_frame  # noqa: E402
from sentiment.io import load_bundle  # noqa: E402
from sentiment.pipeline import run  # noqa: E402
from sentiment.records import Seat  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
AS_OF = datetime(2026, 4, 14, 21, 0, tzinfo=timezone.utc)


class CollectionTests(unittest.TestCase):
    def test_finnhub_story_is_a_republisher_with_a_utc_clock(self) -> None:
        payload = json.loads((FIXTURES / "finnhub_company_news.json").read_text(encoding="utf-8"))
        frame = company_news_frame(payload, "AL")
        self.assertEqual(list(frame["source"]), ["republisher", "republisher"])
        self.assertEqual(list(frame["publisher"]), ["Example Blog", "Example Wire"])
        self.assertEqual(frame.iloc[1]["symbols"], ("AL",))
        self.assertEqual(frame.iloc[0]["symbols"], ("AU", "AL"))
        self.assertEqual(frame.iloc[1]["relevance"], 100.0)
        self.assertEqual(frame.iloc[1]["received_at"].tzinfo, timezone.utc)

    def test_twelve_data_closes_are_utc_prices(self) -> None:
        payload = json.loads((FIXTURES / "twelve_series.json").read_text(encoding="utf-8"))
        frame = price_frame(payload, "AL")
        self.assertEqual(list(frame["symbol"]), ["AL", "AL"])
        self.assertEqual(frame.iloc[0]["close"], 90.0)
        self.assertEqual(str(frame.iloc[0]["at"]), "2026-04-07 20:00:00+00:00")

    def test_bundle_is_scored_by_the_ranker(self) -> None:
        news = json.loads((FIXTURES / "finnhub_company_news.json").read_text(encoding="utf-8"))
        prices = json.loads((FIXTURES / "twelve_series.json").read_text(encoding="utf-8"))
        document, _, _ = document_from_payloads(
            [("AL", news)],
            [("AL", prices)],
            [Seat("A", "AL", "AU")],
            AS_OF,
        )
        path = ROOT / "tests" / "collection" / "_bundle.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        try:
            bundle = load_bundle(path)
            result = run(
                list(bundle.items),
                list(bundle.seats),
                as_of=bundle.as_of,
                prices=list(bundle.prices),
            )
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(result.accepted, 1)
        self.assertEqual(result.refusals, (("ambiguous_symbol", 1),))
        self.assertTrue(all(label.label == "hold" for label in result.labels))
        self.assertEqual(result.session.action, "withhold")
        self.assertEqual(bundle.items[0].source, "republisher")
        self.assertEqual(len(bundle.prices), 2)

    def test_error_payloads_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            company_news_frame([{"headline": "profit", "id": 1}], "AL")
        with self.assertRaises(ValueError):
            price_frame({"status": "error", "message": "bad key"}, "AL")

    def test_cli_writes_a_bundle_from_fixtures(self) -> None:
        seats = ROOT / "tests" / "collection" / "_seats.json"
        out = ROOT / "tests" / "collection" / "_out.json"
        seats.write_text(
            json.dumps([{"sector": "A", "leader": "AL", "underdog": "AU"}]),
            encoding="utf-8",
        )
        try:
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "collection",
                    "--seats",
                    str(seats),
                    "--from",
                    "2026-04-07",
                    "--to",
                    "2026-04-14",
                    "--as-of",
                    "2026-04-14T21:00:00Z",
                    "--finnhub-fixture",
                    str(FIXTURES / "finnhub_company_news.json"),
                    "--twelve-fixture",
                    str(FIXTURES / "twelve_series.json"),
                    "--out",
                    str(out),
                    "--score",
                ],
                cwd=ROOT / "code",
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("stories=4", completed.stdout)
            self.assertIn("session=withhold", completed.stdout)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["items"][0]["source"], "republisher")
        finally:
            seats.unlink(missing_ok=True)
            out.unlink(missing_ok=True)

