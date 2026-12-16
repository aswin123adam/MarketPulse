# Tests

| Folder | What it locks |
| --- | --- |
| [marketpulse](marketpulse/test_method.py) | The Bitcoin experiment method and the seat rule |
| [sentiment](sentiment/test_sentiment.py) | The sentiment ranker |
| [collection](collection/test_collection.py) | Finnhub and Twelve Data shaped into that ranker's bundle |

From the repository root:

```powershell
$env:PYTHONPATH = "code"
python -m unittest discover -s tests/marketpulse -t . -v
python -m unittest discover -s tests/sentiment -t . -v
python -m unittest discover -s tests/collection -t . -v
```

`-t .` keeps these folders from being imported under the same names as the programs in `code/`.
