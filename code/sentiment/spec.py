"""Pre-registered constants for the sentiment ranker.

Papers supply the shape of the rule. A few thresholds had no published
number, and those are marked as choices of this implementation.
"""

from __future__ import annotations

EVIDENCE_FLOOR = 0.20
CONFIDENCE_HITS = 4
RELEVANCE_MIN = 75.0
DUPLICATE_COSINE = 0.80
DUPLICATE_TRADING_DAYS = 5
HALF_LIFE_DAYS = 1.0
HALF_LIFE_SECONDS = HALF_LIFE_DAYS * 24 * 60 * 60
ENTRY_TAIL_PERCENT = 20
MIN_PAIRS = 5
ALREADY_RAN_RETURN = 0.02
FORMATION_DAYS = 7
EARNINGS_DAYS_BEFORE = 2
EARNINGS_DAYS_AFTER = 1
MAX_ROUND_TRIP_BPS = 10.0
MONITOR_SECONDS = 90 * 60
SOURCE_WEIGHTS = {
    "filing": 1.0,
    "wire": 1.0,
    "republisher": 0.5,
}
SESSION_ACTION = "withhold"
