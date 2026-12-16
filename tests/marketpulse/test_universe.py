"""The seat rule uses market cap, price, and dollar volume. No hand-picked names."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

from marketpulse.universe import choose_pair  # noqa: E402


def quote(
    symbol: str,
    price: float,
    shares: float,
    market_cap: float,
    exchange: str = "NYSE",
    name: str | None = None,
) -> dict:
    return {
        "symbol": symbol,
        "longName": name or f"{symbol} Corporation",
        "fullExchangeName": exchange,
        "regularMarketPrice": price,
        "averageDailyVolume3Month": shares,
        "marketCap": market_cap,
    }


class SeatRuleTests(unittest.TestCase):
    def test_leader_is_largest_cap_and_underdog_is_smallest_liquid_cap(self) -> None:
        quotes = [
            quote("BIG", 100, 1_000_000, 500_000_000_000),
            quote("MID", 20, 2_000_000, 5_000_000_000, "NasdaqGS"),
            quote("THIN", 6, 100, 50_000_000),
            quote("SMALL", 8, 3_000_000, 80_000_000, "NasdaqGM"),
            quote("OTC", 10, 5_000_000, 10_000_000, "OTC Markets"),
            quote("WARR", 12, 4_000_000, 5_000_000, name="Example Warrant"),
        ]
        leader, underdog, eligible = choose_pair(quotes)
        self.assertEqual(leader["symbol"], "BIG")
        self.assertEqual(underdog["symbol"], "SMALL")
        self.assertEqual(eligible, 3)

    def test_two_classes_of_one_company_keep_the_heavier_class(self) -> None:
        quotes = [
            quote("BRK-A", 700_000, 300, 1_220_000_000_000, name="Berkshire Hathaway Inc."),
            quote("BRK-B", 500, 6_000_000, 1_218_000_000_000, name="Berkshire Hathaway Inc."),
            quote("SMALL", 10, 3_000_000, 80_000_000),
        ]
        leader, underdog, eligible = choose_pair(quotes)
        self.assertEqual(leader["symbol"], "BRK-B")
        self.assertEqual(underdog["symbol"], "SMALL")
        self.assertEqual(eligible, 3)

    def test_a_sector_with_one_liquid_name_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            choose_pair([quote("ONLY", 40, 1_000_000, 2_000_000_000)])


if __name__ == "__main__":
    unittest.main()
