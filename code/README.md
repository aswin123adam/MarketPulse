# Code

Two programs. They share this folder so one `PYTHONPATH` runs both.

| Folder | What it is |
| --- | --- |
| [marketpulse](marketpulse/__main__.py) | Experiment MP-001 and the US stock seats. Standard library only. |
| [sentiment](sentiment/__init__.py) | The weekly sentiment ranker. Pandas table, numpy weights, Spark batch shell. |
| [examples](examples/widest_gap.json) | The sample bundle for the ranker. |
| [requirements.txt](requirements.txt) | pandas, numpy, and pyspark for the ranker. MarketPulse does not use these. |
| [tools](tools/build_sentiment_mockup.py) | Rebuilds the PDF mockup in `reading/algorithm/`. |

From the repository root:

```powershell
$env:PYTHONPATH = "code"
python -m marketpulse universe
python -m sentiment code/examples/widest_gap.json
```
