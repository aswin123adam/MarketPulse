# MarketPulse

Placeholder application for market signals. The first slice is experiment MP-001: put two free Bitcoin feeds on one bar clock, score one momentum rule under a day-trade profile, a CFD-style profile, and a long-hold profile, and record whether those profiles actually change the action.

The method, expected result, analysis, and limitations are in [experiments/001-cross-source-signal/PROTOCOL.md](experiments/001-cross-source-signal/PROTOCOL.md).

Readings from this project are a research record. They are not investment advice.

## Run

From this directory, with Python 3.11 or newer. No third-party packages.

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python -m marketpulse experiment live
python -m marketpulse experiment replay
python -m marketpulse latest
python -m marketpulse universe
```

`experiment live` downloads public Binance and Coinbase candles, writes a fixture under `experiments/001-cross-source-signal/fixtures/latest/`, and writes `results.json`, `summary.txt`, and `decisions.csv`.

`experiment replay` repeats the scoring from that fixture without the network. It refuses the fixture if the saved pass rules differ from `src/marketpulse/spec.py`.

`latest` prints one current consensus for each profile. It does not re-score the experiment. Add `--json` for the signal contract.

`universe` reads the current US stock listings and writes `data/universe/seats.json`. In each sector the leader is the largest market cap, and the underdog is the smallest market cap, among names priced above $5 with 3-month average daily dollar volume above $20 million.
