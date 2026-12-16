"""Finnhub company news, shaped as stories the ranker can accept."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from sentiment.records import NewsItem

COLUMNS = (
    "item_id",
    "received_at",
    "text",
    "symbols",
    "relevance",
    "source",
    "publisher",
    "url",
)


def fetch_company_news(
    symbol: str,
    start: str,
    end: str,
    api_key: str,
    *,
    timeout: float = 30,
) -> list:
    """GET /company-news. The key stays in the query and is not returned."""
    import requests

    response = requests.get(
        "https://finnhub.io/api/v1/company-news",
        params={"symbol": symbol, "from": start, "to": end, "token": api_key},
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict):
        raise ValueError(payload.get("error") or "Finnhub refused the request")
    return payload


def company_news_frame(payload: list, queried_symbol: str) -> pd.DataFrame:
    """One row per story. source is republisher: this feed is an aggregator, not the wire."""
    rows = [_row(story, queried_symbol) for story in payload]
    frame = pd.DataFrame(rows, columns=list(COLUMNS))
    if frame.empty:
        return frame
    return frame.sort_values(["received_at", "item_id"]).reset_index(drop=True)


def items_from_frame(frame: pd.DataFrame) -> list[NewsItem]:
    items: list[NewsItem] = []
    for row in frame.itertuples(index=False):
        received = row.received_at.to_pydatetime()
        if received.tzinfo is None:
            received = received.replace(tzinfo=timezone.utc)
        items.append(
            NewsItem(
                item_id=str(row.item_id),
                received_at=received,
                text=str(row.text),
                symbols=tuple(row.symbols),
                relevance=float(row.relevance),
                source=str(row.source),
                precision="timestamp",
            )
        )
    return items


def _row(story: dict, queried_symbol: str) -> dict:
    symbols = _symbols(story.get("related"), queried_symbol)
    headline = str(story.get("headline") or "").strip()
    summary = str(story.get("summary") or "").strip()
    text = " ".join(part for part in (headline, summary) if part)
    item_id = story.get("id")
    if item_id is None or str(item_id).strip() == "":
        item_id = story.get("url") or ""
    return {
        "item_id": str(item_id),
        "received_at": _received(story.get("datetime")),
        "text": text,
        "symbols": symbols,
        "relevance": 100.0,
        "source": "republisher",
        "publisher": str(story.get("source") or ""),
        "url": str(story.get("url") or ""),
    }


def _symbols(related: object, queried_symbol: str) -> tuple[str, ...]:
    if related is None or str(related).strip() == "":
        return (queried_symbol,)
    names = tuple(part.strip() for part in str(related).split(",") if part.strip())
    return names or (queried_symbol,)


def _received(value: object) -> pd.Timestamp:
    if value is None or value == "":
        raise ValueError("Finnhub story has no datetime")
    return pd.to_datetime(int(value), unit="s", utc=True)
