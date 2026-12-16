# Sentiment ranker

Start here. This folder is the manual for the algorithm in `code/sentiment`. Edit these pages when you change a rule. The code will not update them for you.

The labels are research signals for the MarketPulse universe: one large-cap leader and one liquid underdog in each sector. They are not investment advice. The open and the close are always withheld.

## Run

From the repository root, in PowerShell:

```powershell
$env:PYTHONPATH = "code"
python -m unittest discover -s tests/sentiment -t . -v
python -m sentiment code/examples/widest_gap.json
python -m sentiment code/examples/widest_gap.json --json
```

The default print is a pandas table, one row per symbol. `--json` prints the same result as a document. Install the sentiment stack once from `code/requirements.txt`. MarketPulse itself stays on the standard library.

```powershell
python -m pip install -r code/requirements.txt
```

A bundle can omit `seats` and point at the current universe instead:

```powershell
python -m sentiment your_bundle.json --seats data/universe/seats.json
```

Naive timestamps in JSON are read as UTC. A timestamp that already ends in `Z` is UTC.

## What you get

Each name comes back as `buy`, `sell`, or `hold`, with a score from −1 to +1, an evidence mass, and a reason code. `hold` is the default. The session block is always `withhold`. `monitor: true` means a fresh wire is still inside a 90-minute log window. That flag is not a trade.

## Where the rules live

| Change this | In |
| --- | --- |
| Thresholds | `code/sentiment/spec.py` |
| Positive and negative words | `code/sentiment/lexicon.py` |
| What gets dropped before scoring | `code/sentiment/clean.py` |
| Decay and the −1 to +1 score | `code/sentiment/score.py` |
| Buy, sell, hold | `code/sentiment/rank.py` |
| Open and close | `code/sentiment/session.py` |
| Pandas gold table | `code/sentiment/frames.py` |
| Spark batch for Databricks | `code/sentiment/spark.py` |
| Finnhub stories and Twelve Data closes | `code/collection/` |

Read [how the algorithm works](how-the-algorithm-works.md) for the path from a story to a label. Read [how to change it](how-to-change-it.md) before you edit a number.

## Dependencies

`code/requirements.txt` lists pandas, numpy, pyspark, requests, and python-dotenv. Requests and python-dotenv are only for collection. Numpy weights the stories. Pandas is the table you see when you run the module, and the table a job would write. Pyspark is the batch shell in `sentiment.spark.score_decision`: it filters the news table to the clock and the seated symbols, then returns a Spark DataFrame of the same columns. On Databricks those three libraries are already on the runtime. Use that PySpark. Do not pip-install another Spark build onto the cluster. A neural model such as FinBERT is still not wired in. You can pass your own word lists. See [how to change it](how-to-change-it.md).

## Worked file

`code/examples/widest_gap.json` is five sector pairs. Every pair is scored +1 against −1, so every gap is the same size. The pair with the most evidence, sector A, is the one buy and the one sell. The other eight names are `outside_tail`. The session is `withhold` with `monitor: true`, because the wires are fresh and no price file was supplied.
