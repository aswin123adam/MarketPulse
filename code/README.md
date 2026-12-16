# Code

The programs share this folder so one `PYTHONPATH` runs all of them.

| Folder | What it is |
| --- | --- |
| [marketpulse](marketpulse/__main__.py) | Experiment MP-001 and the US stock seats. Standard library only. |
| [sentiment](sentiment/__init__.py) | The weekly sentiment ranker. Pandas table, numpy weights, Spark batch shell. |
| [collection](collection/__main__.py) | Finnhub stories and Twelve Data closes, written as the bundle the ranker scores. |
| [examples](examples/widest_gap.json) | The sample bundle for the ranker. |
| [requirements.txt](requirements.txt) | pandas, numpy, and pyspark for the ranker. requests and python-dotenv for collection. MarketPulse does not use these. |
| [tools](tools/build_sentiment_mockup.py) | Rebuilds the PDF mockup in `reading/algorithm/`. |

From the repository root:

```powershell
$env:PYTHONPATH = "code"
python -m marketpulse universe
python -m sentiment code/examples/widest_gap.json
python -m collection --seats data/universe/seats.json --from 2026-04-07 --to 2026-04-14 --out data/collected/bundle.json --score
```

Collection reads `FINNHUB_API_KEY` and `TWELVE_DATA_API_KEY` from the environment. `--finnhub-fixture` and `--twelve-fixture` build the same bundle from saved JSON.
