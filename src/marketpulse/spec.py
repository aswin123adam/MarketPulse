"""Locked rules for experiment MP-001.

These values were chosen before the live run. Replay refuses a fixture
whose saved copy of this snapshot does not match the current process.
"""

from __future__ import annotations

EXPERIMENT_ID = "MP-001"
INSTRUMENT = "BTC-USD"
PROTOCOL_VERSION = 1

HYPOTHESIS = (
    "Two free public Bitcoin candle feeds, Binance BTC-USDT and Coinbase "
    "BTC-USD, can be placed on one bar clock. Their one-bar returns move "
    "together. One momentum rule then gives the same sign on both feeds more "
    "often than chance, for a day-trade profile, a CFD-style profile, and a "
    "long-hold profile. Changing only that profile changes the end-of-day "
    "action between day-trade and long-hold on some days, and not on almost "
    "every day."
)

DECISION_DAYS = 60
WARMUP_DAYS = 30

MATCH_RATE_MIN = 0.95
RETURN_CORR_MIN = 0.80
SIGN_AGREEMENT_MIN = 0.70
FAMILY_ALPHA = 0.05
N_SIGN_TESTS = 3
SIGN_P_MAX = FAMILY_ALPHA / N_SIGN_TESTS
MIN_DECISIONS = 30
MIN_RETURN_PAIRS = 30
MIN_CUSTOM_DATES = 30
CUSTOM_DISAGREE_MIN = 0.15
CUSTOM_DISAGREE_MAX = 0.85
INVALID_RATE_MAX = 0.01
OFF_GRID_RATE_MAX = 0.01
CONFLICT_RATE_MAX = 0.01

INTERVAL_SECONDS = {"1h": 3600, "6h": 21600, "1d": 86400}
BARS_PER_DAY = {"1h": 24, "6h": 4, "1d": 1}

BINANCE_SYMBOL = "BTCUSDT"
COINBASE_PRODUCT = "BTC-USD"
BINANCE_URL = "https://api.binance.com/api/v3/klines"
COINBASE_URL = "https://api.exchange.coinbase.com/products/BTC-USD/candles"

USER_AGENT = "MarketPulse/0.1 (MP-001 experiment)"
REQUEST_PAUSE_SECONDS = 0.25
HTTP_TIMEOUT_SECONDS = 30
HTTP_ATTEMPTS = 3
BINANCE_PAGE_BARS = 1000
COINBASE_PAGE_BARS = 290
FETCH_BUFFER_BARS = 5
MAX_PAGES = 12


def criteria_snapshot() -> dict:
    """JSON-ready copy of the pass rules. Replay requires an exact match."""
    return {
        "protocol_version": PROTOCOL_VERSION,
        "decision_days": DECISION_DAYS,
        "warmup_days": WARMUP_DAYS,
        "match_rate_min": MATCH_RATE_MIN,
        "return_correlation_min": RETURN_CORR_MIN,
        "sign_agreement_min": SIGN_AGREEMENT_MIN,
        "family_alpha": FAMILY_ALPHA,
        "sign_tests": N_SIGN_TESTS,
        "sign_p_max": SIGN_P_MAX,
        "min_decisions": MIN_DECISIONS,
        "min_return_pairs": MIN_RETURN_PAIRS,
        "min_custom_dates": MIN_CUSTOM_DATES,
        "custom_disagreement_min": CUSTOM_DISAGREE_MIN,
        "custom_disagreement_max": CUSTOM_DISAGREE_MAX,
        "invalid_rate_max": INVALID_RATE_MAX,
        "off_grid_rate_max": OFF_GRID_RATE_MAX,
        "conflict_rate_max": CONFLICT_RATE_MAX,
    }
