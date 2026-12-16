# How to change it

Edit the code, then edit this folder so the manual still matches. The tests in `tests/sentiment/test_sentiment.py` are the lock. Run them after a change:

```powershell
$env:PYTHONPATH = "code"
python -m unittest discover -s tests/sentiment -t . -v
```

A failing test means the new rule disagrees with a case that was deliberate. Either update the test because you meant the new behavior, or put the rule back.

## Thresholds

All of these are in `code/sentiment/spec.py`.

| Constant | Now | If you raise it | If you lower it |
| --- | --- | --- | --- |
| `EVIDENCE_FLOOR` | 0.20 | More names stay unscored, so more pairs hold. | A single soft word can open a score. |
| `CONFIDENCE_HITS` | 4 | It takes more listed words to reach full confidence. | One or two words dominate the weight. |
| `RELEVANCE_MIN` | 75 | Stories where the firm is only mentioned are dropped. | Weaker entity links get into the score. |
| `DUPLICATE_COSINE` | 0.80 | Only near-copies are dropped. | Mildly similar headlines collapse together. |
| `DUPLICATE_TRADING_DAYS` | 5 | Repeats are chased for longer. | An old headline stops blocking a new one sooner. |
| `HALF_LIFE_DAYS` | 1 | Yesterday's story stays heavy. | The score forgets faster than the one-to-two-day news effect in the notes. |
| `ENTRY_TAIL_PERCENT` | 20 | More pairs can be buy/sell. | The book gets thinner. Five pairs still open at least one. |
| `MIN_PAIRS` | 5 | You need a wider scored book before any label leaves hold. | A handful of pairs can open a tail. |
| `ALREADY_RAN_RETURN` | 0.02 | A larger jump is required before the buy is blocked. | Smaller run-ups force hold. |
| `FORMATION_DAYS` | 7 | The run-up is measured over a longer calendar window. | The run-up looks at a shorter window. |
| `EARNINGS_DAYS_BEFORE` | 2 | The blackout starts earlier. | You score closer to the announcement. |
| `EARNINGS_DAYS_AFTER` | 1 | Hold lasts longer after earnings. | The pair can be labeled again sooner. |
| `MAX_ROUND_TRIP_BPS` | 10 | You tolerate a wider spread before forcing hold. | More names fail the cost gate. The gate runs only when the bundle includes `round_trip_bps`. |
| `MONITOR_SECONDS` | 5400 | The fresh-wire log stays on longer. | The log goes quiet sooner. It never creates a trade. |
| `SOURCE_WEIGHTS` | filing 1, wire 1, republisher 0.5 | A heavier republisher lets copies move the score. | A lighter wire makes filings dominate. |

`SESSION_ACTION` is `withhold`. Changing that string does not create an open or a close rule. The session module does not have a buy path. Adding one means new research, not a one-line edit. The day-trade note in the research folder is why.

## Words

`code/sentiment/lexicon.py` holds `POSITIVE` and `NEGATIVE`. A word in both sets raises `ValueError` at startup. Words that are ordinary in a filing (`liability`, `tax`, `capital`) are left out on purpose.

To try another list without editing the file, build a `Lexicon` and pass it to `run()` or `roll()`:

```python
from sentiment import Lexicon, run

mine = Lexicon(positive=frozenset({"beat"}), negative=frozenset({"miss"}))
result = run(items, seats, as_of=as_of, lexicon=mine)
```

The official Loughran-McDonald lists are larger and are the right upgrade if you want the dictionary those papers used. Download them from the authors and load the words into a `Lexicon`. Do not paste a partial memory of the list in and treat it as the full dictionary.

Negation covers only the single word before a hit. "not a clear profit" still counts `profit` as positive, because `clear` sits in between. Extending that window is a change to `Lexicon.polarity` in `lexicon.py`.

## Inputs you can add without a code change

The JSON bundle already accepts:

- `prior_labels`: symbol to `buy`, `sell`, or `hold`. `roll()` fills this for you across clocks.
- `earnings`: symbol to `YYYY-MM-DD`.
- `prices`: `{symbol, at, close}`. Used for the 2 percent run-up and for the monitor flag.
- `round_trip_bps`: symbol to a round-trip cost in basis points. Leave the key out to skip the cost gate. An empty object blocks every pair, because each name is then missing a cost.
- `source`: `filing`, `wire`, or `republisher`.

Seat files may be a list of `{sector, leader, underdog}` or a MarketPulse `seats.json` with `fields`.

## Pandas and Spark

`labels_frame(result)` is the gold table: one row per symbol, with `as_of`, the score, the evidence, the label, the reason, and the session columns repeated so a Delta write has a single grain. Column names live in `COLUMNS` in `code/sentiment/frames.py`.

`sentiment.spark.score_decision(news, seats, as_of)` is the Databricks entry. `news` is one row per story and symbol (`item_id`, `received_at`, `text`, `symbol`, `relevance`, `source`). `seats` is `sector`, `leader`, `underdog`. Spark drops anything received after the clock and anything outside the seats, then the same `run()` ranks that batch. Filter a long archive down to the lookback in the notebook before you call it. The rank is not a distributed join. On Databricks the runtime sets the Python worker. A local Windows Spark install has to set `PYSPARK_PYTHON` to `python.exe` itself before the session starts.

## Checks worth keeping

If you change the ranker, keep these cases true unless you have decided the opposite and written it down here:

- A story after `as_of` does not move the score.
- A name with no score is not the short leg of a pair.
- Two names in one sector are not turned into +1 and −1 by a z-score. A gap of 0.1 and a gap of 2 do not get the same rank.
- Fewer than five scored pairs produces no buy and no sell.
- An open buy becomes hold, not sell, on the week it would flip.
- Earnings, a round trip of 10 basis points or more, or a 2 percent run-up in the buy name, holds both names.
- The session action stays `withhold`.
