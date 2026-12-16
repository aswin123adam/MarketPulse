"""Databricks-shaped batch. Spark filters the tape. The rank stays one cross-section.

The buy/sell book is a few dozen names at one clock, so the rank runs once
on that filtered batch. Callers on a cluster should restrict `news` to the
lookback and the seated symbols before this function sees it. The function
also drops rows received after `as_of` and rows whose symbol is not seated.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from sentiment.frames import labels_frame
from sentiment.pipeline import run
from sentiment.records import NewsItem, Seat


def score_decision(news, seats, as_of: datetime, **run_kwargs):
    """Filter a Spark news table and return a Spark DataFrame of labels.

    `news` columns: item_id, received_at, text, symbol, relevance, source.
    Optional column: precision (default timestamp).
    `seats` columns: sector, leader, underdog.
    """
    if as_of.tzinfo is None:
        raise ValueError("as_of needs a timezone")
    from pyspark.sql import functions as F

    seat_frame = _collect_pandas(seats.select("sector", "leader", "underdog"))
    symbols = pd.unique(pd.concat([seat_frame["leader"], seat_frame["underdog"]], ignore_index=True))
    scoped = news.where(F.col("received_at") <= F.lit(_spark_timestamp(as_of))).where(
        F.col("symbol").isin([str(symbol) for symbol in symbols])
    )
    items = _items(_collect_pandas(scoped))
    seat_list = [
        Seat(sector=row.sector, leader=row.leader, underdog=row.underdog)
        for row in seat_frame.itertuples(index=False)
    ]
    result = run(items, seat_list, as_of=as_of, **run_kwargs)
    return news.sparkSession.createDataFrame(labels_frame(result))


def _collect_pandas(frame) -> pd.DataFrame:
    """Build a pandas frame without Spark's toPandas, which still imports distutils."""
    rows = frame.collect()
    columns = frame.columns
    if not rows:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame([row.asDict() for row in rows], columns=columns)


def _items(frame: pd.DataFrame) -> list[NewsItem]:
    items: list[NewsItem] = []
    for row in frame.itertuples(index=False):
        items.append(
            NewsItem(
                item_id=str(row.item_id),
                received_at=_utc(row.received_at),
                text=str(row.text),
                symbols=(str(row.symbol),),
                relevance=float(row.relevance),
                source=str(row.source),
                precision=str(getattr(row, "precision", "timestamp")),
            )
        )
    return items


def _utc(value: datetime) -> datetime:
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _spark_timestamp(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(tzinfo=None)
