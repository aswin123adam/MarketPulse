"""Write the JSON document `sentiment.io.load_bundle` already reads."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from collection.finnhub import company_news_frame, items_from_frame
from collection.twelve import price_frame, prices_from_frame
from sentiment.records import NewsItem, PricePoint, Seat


def collected_frames(
    news_payloads: list[tuple[str, list]],
    price_payloads: list[tuple[str, dict]],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    news = pd.concat(
        [company_news_frame(payload, symbol) for symbol, payload in news_payloads],
        ignore_index=True,
    )
    prices = pd.concat(
        [price_frame(payload, symbol) for symbol, payload in price_payloads],
        ignore_index=True,
    )
    if news.empty:
        news = company_news_frame([], "")
    else:
        news = news.sort_values(["received_at", "item_id"]).reset_index(drop=True)
    if prices.empty:
        prices = price_frame({"values": []}, "")
    else:
        prices = prices.sort_values(["symbol", "at"]).reset_index(drop=True)
    return news, prices


def bundle_document(
    items: list[NewsItem],
    prices: list[PricePoint],
    seats: list[Seat],
    as_of: datetime,
) -> dict:
    if as_of.tzinfo is None:
        raise ValueError("as_of needs a timezone")
    return {
        "as_of": _iso(as_of),
        "seats": [
            {"sector": seat.sector, "leader": seat.leader, "underdog": seat.underdog}
            for seat in seats
        ],
        "items": [
            {
                "item_id": item.item_id,
                "received_at": _iso(item.received_at),
                "text": item.text,
                "symbols": list(item.symbols),
                "relevance": item.relevance,
                "source": item.source,
                "precision": item.precision,
            }
            for item in items
        ],
        "prices": [
            {"symbol": point.symbol, "at": _iso(point.at), "close": point.close}
            for point in prices
        ],
    }


def write_bundle(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def document_from_payloads(
    news_payloads: list[tuple[str, list]],
    price_payloads: list[tuple[str, dict]],
    seats: list[Seat],
    as_of: datetime,
) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    news, prices = collected_frames(news_payloads, price_payloads)
    document = bundle_document(
        items_from_frame(news),
        prices_from_frame(prices),
        seats,
        as_of,
    )
    return document, news, prices


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
