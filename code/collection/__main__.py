"""Collect Finnhub stories and Twelve Data closes into a ranker bundle.

Keys are read from the environment: FINNHUB_API_KEY and TWELVE_DATA_API_KEY.
Pass fixture files to build the same bundle without the network.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from collection.bundle import document_from_payloads, write_bundle
from collection.finnhub import fetch_company_news
from collection.twelve import fetch_closes
from sentiment.frames import labels_frame
from sentiment.io import load_bundle, load_marketpulse_seats
from sentiment.pipeline import run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write a sentiment bundle from Finnhub and Twelve Data.")
    parser.add_argument("--seats", type=Path, required=True, help="MarketPulse seats.json or a seat list")
    parser.add_argument("--from", dest="start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--to", dest="end", required=True, help="YYYY-MM-DD")
    parser.add_argument("--as-of", dest="as_of", help="Decision clock. Defaults to the end date at 21:00 UTC.")
    parser.add_argument("--out", type=Path, required=True, help="Bundle JSON the ranker reads")
    parser.add_argument("--finnhub-fixture", type=Path, help="Saved company-news JSON, used for every symbol")
    parser.add_argument("--twelve-fixture", type=Path, help="Saved time_series JSON, used for every symbol")
    parser.add_argument("--score", action="store_true", help="Score the bundle and print the label table")
    args = parser.parse_args(argv)

    seats = load_marketpulse_seats(args.seats)
    symbols = list(dict.fromkeys(symbol for seat in seats for symbol in (seat.leader, seat.underdog)))
    as_of = _as_of(args.as_of, args.end)
    news_payloads = [(symbol, _news(symbol, args)) for symbol in symbols]
    price_payloads = [(symbol, _prices(symbol, args)) for symbol in symbols]
    document, news, prices = document_from_payloads(news_payloads, price_payloads, seats, as_of)
    write_bundle(args.out, document)
    print(f"wrote {args.out} stories={len(news)} prices={len(prices)} as_of={document['as_of']}")
    if args.score:
        bundle = load_bundle(args.out)
        result = run(
            list(bundle.items),
            list(bundle.seats),
            as_of=bundle.as_of,
            prices=list(bundle.prices),
        )
        print(f"session={result.session.action} monitor={result.session.monitor} accepted={result.accepted}")
        print(labels_frame(result).to_string(index=False))
    return 0


def _news(symbol: str, args: argparse.Namespace) -> list:
    if args.finnhub_fixture is not None:
        return json.loads(args.finnhub_fixture.read_text(encoding="utf-8"))
    key = _key("FINNHUB_API_KEY")
    return fetch_company_news(symbol, args.start, args.end, key)


def _prices(symbol: str, args: argparse.Namespace) -> dict:
    if args.twelve_fixture is not None:
        return json.loads(args.twelve_fixture.read_text(encoding="utf-8"))
    key = _key("TWELVE_DATA_API_KEY")
    return fetch_closes(symbol, args.start, args.end, key)


def _key(name: str) -> str:
    _load_env()
    key = os.getenv(name, "").strip()
    if not key:
        raise SystemExit(f"{name} is not set")
    return key


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _as_of(value: str | None, end: str) -> datetime:
    if value:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        parsed = datetime.fromisoformat(end + "T21:00:00+00:00")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


if __name__ == "__main__":
    sys.exit(main())
