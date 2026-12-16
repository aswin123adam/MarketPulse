"""Twelve Data closes, shaped as the ranker's price series."""

from __future__ import annotations

from datetime import timezone

import pandas as pd

from sentiment.records import PricePoint

COLUMNS = ("symbol", "at", "close")


def fetch_closes(
    symbol: str,
    start: str,
    end: str,
    api_key: str,
    *,
    interval: str = "1day",
    timeout: float = 30,
) -> dict:
    """GET /time_series in UTC. The key stays in the query and is not returned."""
    import requests

    response = requests.get(
        "https://api.twelvedata.com/time_series",
        params={
            "symbol": symbol,
            "interval": interval,
            "start_date": start,
            "end_date": end,
            "timezone": "UTC",
            "apikey": api_key,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") == "error" or "values" not in payload:
        raise ValueError(payload.get("message") or "Twelve Data refused the request")
    return payload


def price_frame(payload: dict, symbol: str) -> pd.DataFrame:
    if payload.get("status") == "error":
        raise ValueError(payload.get("message") or "Twelve Data refused the request")
    rows = []
    for point in payload.get("values", []):
        rows.append(
            {
                "symbol": symbol,
                "at": pd.to_datetime(point["datetime"], utc=True),
                "close": float(point["close"]),
            }
        )
    frame = pd.DataFrame(rows, columns=list(COLUMNS))
    if frame.empty:
        return frame
    return frame.sort_values("at").reset_index(drop=True)


def prices_from_frame(frame: pd.DataFrame) -> list[PricePoint]:
    prices: list[PricePoint] = []
    for row in frame.itertuples(index=False):
        at = row.at.to_pydatetime()
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        prices.append(PricePoint(symbol=str(row.symbol), at=at, close=float(row.close)))
    return prices
