# MarketPulse

Research signals. Not investment advice.

Four folders. Open the one that matches what you are doing.

| Folder | What is in it |
| --- | --- |
| [reading](reading/README.md) | Manuals, research notes, the report, and the experiment write-up |
| [code](code/README.md) | The programs: the Bitcoin experiment and the sentiment ranker |
| [tests](tests/README.md) | The checks for those two programs |
| [data](data/universe/seats.json) and [experiments](experiments/001-cross-source-signal) | The stock seats, and the recorded MP-001 run |

## Run the Bitcoin experiment

From this directory, with Python 3.11 or newer. No third-party packages.

```powershell
$env:PYTHONPATH = "code"
python -m unittest discover -s tests/marketpulse -t . -v
python -m marketpulse experiment live
python -m marketpulse experiment replay
python -m marketpulse latest
python -m marketpulse universe
```

`experiment live` downloads public Binance and Coinbase candles, writes a fixture under `experiments/001-cross-source-signal/fixtures/latest/`, and writes `results.json`, `summary.txt`, and `decisions.csv`.

`experiment replay` repeats the scoring from that fixture without the network. It refuses the fixture if the saved pass rules differ from `code/marketpulse/spec.py`.

`latest` prints one current consensus for each profile. It does not re-score the experiment. Add `--json` for the signal contract.

`universe` reads the current US stock listings and writes `data/universe/seats.json`. In each sector the leader is the largest market cap, and the underdog is the smallest market cap, among names priced above $5 with 3-month average daily dollar volume above $20 million.

The method is in [reading/experiments/001-cross-source-signal.md](reading/experiments/001-cross-source-signal.md).

## Run the sentiment ranker

Install pandas, numpy, and pyspark once, then score the sample bundle. The manual is [reading/algorithm](reading/algorithm/README.md).

```powershell
python -m pip install -r code/requirements.txt
$env:PYTHONPATH = "code"
python -m unittest discover -s tests/sentiment -t . -v
python -m sentiment code/examples/widest_gap.json
python -m collection --seats data/universe/seats.json --from 2026-04-07 --to 2026-04-14 --out data/collected/bundle.json --score
```

Collection is the Finnhub and Twelve Data intake. It writes the bundle, then the same ranker scores it. Keys stay in `FINNHUB_API_KEY` and `TWELVE_DATA_API_KEY`.
