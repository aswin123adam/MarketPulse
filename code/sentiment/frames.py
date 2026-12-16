"""Gold table for one decision. One row per symbol."""

from __future__ import annotations

import pandas as pd

from sentiment.records import WeekResult

COLUMNS = (
    "as_of",
    "symbol",
    "sector",
    "role",
    "score",
    "evidence",
    "label",
    "reason",
    "session_action",
    "monitor",
)


def labels_frame(result: WeekResult) -> pd.DataFrame:
    """Return the rank as a pandas DataFrame, ready to write or to display."""
    as_of = result.as_of
    rows = [
        {
            "as_of": as_of,
            "symbol": label.symbol,
            "sector": label.sector,
            "role": label.role,
            "score": label.score,
            "evidence": label.evidence,
            "label": label.label,
            "reason": ",".join(label.reasons),
            "session_action": result.session.action,
            "monitor": result.session.monitor,
        }
        for label in result.labels
    ]
    frame = pd.DataFrame(rows, columns=COLUMNS)
    frame["score"] = pd.to_numeric(frame["score"], errors="coerce")
    frame["evidence"] = pd.to_numeric(frame["evidence"], errors="coerce")
    frame["monitor"] = frame["monitor"].astype("boolean")
    return frame
