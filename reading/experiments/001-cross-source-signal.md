# Experiment MP-001

This file is the pre-registered method. The pass rules below were fixed before the live run. `code/marketpulse/spec.py` is the copy the program enforces. Replay stops if a saved fixture does not match that copy.

## Hypothesis

Two free public Bitcoin candle feeds, Binance BTC-USDT and Coinbase BTC-USD, can be placed on one bar clock. Their one-bar returns move together. One momentum rule then gives the same sign on both feeds more often than chance, for a day-trade profile, a CFD-style profile, and a long-hold profile. Changing only that profile changes the end-of-day action between day-trade and long-hold on some days, and not on almost every day.

## Method

The instrument is BTC-USD. Binance is read as BTCUSDT. Coinbase is read as BTC-USD. No API key is used.

One code path builds every signal:

1. Download closed candles.
2. Keep a bar only when its open time sits on the interval grid and its close time is at or before the run clock.
3. On a repeated timestamp, keep the first copy. A repeated timestamp with a different close is counted as a conflict.
4. Compute momentum as `close now / close lookback bars ago - 1`. If the earlier bar is missing, skip that timestamp. Do not bridge a gap.
5. Mark the sign positive, negative, or zero.
6. Mark the action long when momentum is above the profile threshold. Mark it short when shorts are allowed and momentum is below the negative threshold. Otherwise mark it flat.

The run clock is taken once, at the start, and stored in the fixture. Bars that close after that instant are dropped. The same cutoff is used on replay.

### Profiles

Warmup is 30 days. The decision window after warmup is 60 days. Each profile keeps `(60 + 30)` days of its own bars.

| Profile | Interval | Lookback | Threshold | Shorts | End-of-day bar |
| --- | --- | --- | --- | --- | --- |
| day_trade | 1h | 24 bars (24 hours) | 1% | allowed | 23:00 UTC |
| cfd | 6h | 20 bars (5 days) | 2% | allowed | 18:00 UTC |
| long_hold | 1d | 30 bars (30 days) | 5% | not allowed | 00:00 UTC |

The CFD profile is a medium horizon that may go short. It does not price a CFD contract.

### Download

Binance: `GET https://api.binance.com/api/v3/klines` with `symbol=BTCUSDT`.

Coinbase: `GET https://api.exchange.coinbase.com/products/BTC-USD/candles`.

Pages are 1000 bars on Binance and 290 bars on Coinbase. The walk moves backward until closed bars cover the history plus 5 extra bars, a page comes back empty, or 12 pages are reached. Requests pause 0.25 seconds apart and retry up to 3 times on HTTP 429 and 5xx. The raw pages, URLs, and a SHA-256 of each saved file are the fixture.

### What is compared

Clock match uses only equal open timestamps. Inside the overlap, every grid bucket from the first shared edge to the last is expected. A bucket missing on either feed is a miss.

One-bar return correlation uses timestamps where both feeds have a previous bar exactly one interval earlier.

Sign agreement uses timestamps where both feeds have a full lookback. The primary test is the sign, before the threshold. The long/short/flat action is reported and is not a pass rule.

The customization contrast uses the consensus action, meaning both feeds show the same action. For each UTC date it takes the day-trade bar at 23:00, the CFD bar at 18:00, and the long-hold bar at 00:00. The pre-registered pair is day-trade versus long-hold. The other pairs are descriptive.

Three sign tests share one 5% family error rate, so each p-value cutoff is `0.05 / 3`.

## Expected result

Support for unification, on every profile:

- overlap of at least 30 buckets
- clock match of at least 95%
- at least 30 paired one-bar returns
- return correlation of at least 0.80
- invalid, off-grid, and conflicting rows each at or below 1% of downloaded rows

Support for signal stability, on every profile, and only when that profile's clock match passed:

- at least 30 paired momentum readings
- sign agreement of at least 70%
- one-sided binomial p-value, against a fair coin, below `0.05 / 3`

Support for customization:

- at least 30 UTC dates with a consensus action on both day-trade and long-hold
- disagreement on those dates between 15% and 85%

A failed data-quality or sample-size check makes that claim inconclusive. A failed match, correlation, agreement, p-value, or disagreement band, with enough data, weakens that claim. A failed clock match also makes signal stability inconclusive, because the paired signs would be a subset of the clock.

The expected picture, before seeing this window, is a tight clock, return correlation well above 0.80, sign agreement well above 70%, and day-trade versus long-hold disagreement inside the band. The run is not expected to say whether any profile makes money.

## Analysis

For each profile the program records:

- bars kept from each feed
- clock match rate
- Pearson correlation of paired one-bar simple returns
- sign agreement, a 95% Wilson interval, and the one-sided binomial p-value
- action agreement and long/short/flat counts, as description
- sign agreement on the subset where at least one absolute momentum exceeds the threshold, as description
- the latest consensus action

The family verdict is support only when every check for that claim passes. One blocked check makes the claim inconclusive. A failed check with no blocked check weakens it.

Outputs from a live run, and from replay of that same fixture:

- `experiments/001-cross-source-signal/fixtures/latest/` — raw pages, manifest, hashes
- `experiments/001-cross-source-signal/results.json` — metrics, checks, verdicts
- `experiments/001-cross-source-signal/summary.txt` — the same result in text
- `experiments/001-cross-source-signal/decisions.csv` — every paired momentum reading

Replay loads the fixture, checks the hash and the locked rules, and runs the same scoring code. It does not download anything.

Offline tests in `tests/test_method.py` cover parsing, the gap rule, the three actions, the verdict combinations, and a fixture that replays to the same verdict twice.

## Limitations

- The series is one asset, BTC, over one 90-day span. Equities, FX, and other regimes are outside this run.
- Binance is quoted in USDT and Coinbase in USD. A small stablecoin basis can flip the sign of a tiny momentum.
- Both feeds watch the same Bitcoin market. Agreement here is evidence that the adapter and the rule are stable on these two feeds. It is not evidence about a feed the program has not seen, including paid APIs.
- The momentum rule is a placeholder. Agreement is not profit, not a risk-adjusted return, and not a recommendation to trade.
- Lookbacks and thresholds were set in advance and were not fit to this sample.
- The CFD profile only changes the horizon and allows shorts. Spread, financing, leverage, and margin are outside the measurement.
- Long-hold cannot go short, so some disagreements with day-trade come from that rule.
- The join accepts equal open times only. A shifted exchange clock fails the match on purpose.
- The public endpoints can gap, rate-limit, or change. A later live run will not match this fixture. Replay reproduces this fixture only.
- This is one snapshot. `marketpulse latest` refreshes the same contract once. It is not a streaming service.
- Costs, slippage, funding, and position size are not modeled.
- Pass or fail is about measurement and profile behavior. It is not a trading result.
