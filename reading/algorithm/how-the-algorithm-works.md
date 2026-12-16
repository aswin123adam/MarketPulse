# How the algorithm works

One decision time goes through four steps. Nothing later in the pipeline can see a story that failed an earlier step, and nothing can see a story whose receipt time is after `as_of`.

```
stories + seats + as_of
        |
        v
   1. Clean
        |
        v
   2. Score each symbol
        |
        v
   3. Rank sector pairs into buy / sell / hold
        |
        v
   4. Session hint, always withhold
        |
        v
   5. One pandas row per symbol
```

`run()` does one clock. `labels_frame()` turns that clock into a DataFrame. `roll()` walks a list of clocks and feeds each week's labels in as the next week's prior labels. On Spark, `sentiment.spark.score_decision` filters `received_at` and the seated symbols, then calls the same `run()`. The rank is one cross-section, so it runs on that filtered batch rather than as a shuffled join.

## 1. Clean

A story enters the score only when all of these are true:

- It has an id, a timezone, and `precision: "timestamp"`. A date with no time is refused. The receipt time is when this feed could have been read, not the day the event is about.
- The text is non-empty.
- Relevance is from 0 to 100 and at least 75.
- Exactly one symbol is attached. Zero tickers, or two, is an ambiguous link and is refused.
- The source is `filing`, `wire`, or `republisher`. `social` is refused. Any other source string is refused.
- It is not a repeat. Against an earlier story for the same symbol, inside five weekdays, a bag-of-words cosine of 0.80 or more drops the later copy. Weekends are not counted. Exchange holidays are not on the calendar.

Stories timestamped after `as_of` are skipped for this decision. They are not counted as refusals, because a later clock may still use them.

## 2. Score

Each kept story becomes a signed hit on the lexicon.

A listed word counts +1 or −1. `not`, `no`, `never`, `neither`, `nor`, and `without` flip the next listed word. `n't` is rewritten to `not` before that, so "didn't beat" counts as negative. Hyphens are removed, so `write-off` matches `writeoff`. Words that are not on either list are ignored. If the story has no listed word, it adds no weight.

The document score is `(positive hits − negative hits) / hits`, which is already on [−1, +1]. Confidence is `min(1, hits / 4)`, so four listed words saturate confidence.

The story's weight is:

```
confidence * (relevance / 100) * source weight * decay
```

Source weights are `filing` 1, `wire` 1, `republisher` 0.5. Decay has a half-life of one day:

```
exp(−ln(2) * age_in_seconds / 86400)
```

A story that is exactly one day old has half the weight of the same story at `as_of`.

Evidence `V` is the sum of the weights. The symbol score is the weighted average of the document scores when `V` is at least 0.20. Below that floor the score is missing, not zero. One word `profit` at relevance 75 has weight 0.1875 and stays missing. The same word at relevance 100 has weight 0.25 and scores +1.

A clean week with no story, and a week whose stories were all refused, both leave the score missing. The ranker is not allowed to call that a sell.

Example that the tests lock: a fresh four-word `profit` (weight 1) and a one-day-old four-word `loss` (weight 0.5) score `(1 − 0.5) / 1.5 = 1/3`.

## 3. Rank

Seats are pairs. The leader and the underdog each need their own score. If either score is missing, both names are `hold` with reason `no_bilateral_evidence`. A strong story about only one name does not become a one-sided buy, and it does not make the quiet name a sell.

The gap is the absolute difference of the two scores. With two names, a z-score inside the sector would always be +1 and −1 and would throw away the size of the disagreement, so the ranker uses the raw gap.

The cross-section is the set of pairs that have both scores. Fewer than five such pairs and every name is `hold` with `cross_section_too_small`. A tail needs a book. Five is the minimum chosen for this implementation. The published work does not give a minimum count for a two-name-per-sector universe.

When at least five pairs qualify, the entry count is 20 percent of that count, rounded half up, and at least one. Five pairs open one pair. Eleven pairs open two. Ordering is:

1. Larger absolute gap first.
2. If the gaps match, larger combined evidence first.
3. If those match, sector name A to Z.

The higher score in an opened pair is `buy`. The lower score is `sell`. A gap of zero is `flat_gap` and both names stay `hold`.

An open pair does not have to win the tail again next week to stay open. It stays open while its gap is strictly above the median gap of the current cross-section (`continue`). At or below that median, and outside the new tail, it exits (`exited_through_median`). A buy cannot become a sell on the next clock. The pair is `hold` for that week (`pass_through_hold`), and only a later week can open the other way. A stored prior that is buy on one name and hold on the other is `prior_pair_broken` and is not treated as an open book.

Three gates then force the whole pair to `hold`. One blocked name blocks both, because the book is not allowed to keep a single leg.

- Earnings. From two weekdays before the announcement through one weekday after, including the announcement date. Holidays are not skipped.
- Cost. Used only when you pass `round_trip_bps`. A name at or above 10 basis points, or a name missing from that map, blocks the pair. Omit the map and this gate stays off.
- A run-up. Used only when you pass prices. The buy name is blocked when its close at `as_of` is at least 2 percent above its close seven calendar days earlier. A decline in the sell name does not block. The 2 percent band is a choice of this implementation. The papers say to stand aside after the price has already jumped, and they do not publish the cutoff.

Prices and costs you do not pass are not invented.

## 4. Session

The action is `withhold` on every clock. That covers the cash open and the close. The research record does not support a same-session scalp: overnight news is already in the pre-open print, a wire is absorbed in seconds, and the closing auction is mostly gone within a few hundred milliseconds.

`monitor` is true when an accepted wire is less than 90 minutes old and, if you passed prices for that symbol, the move since the wire is under 2 percent. No prices means the log still flags the fresh wire. The note in the output says the flag is a log line, not a trade.

## Reason codes

| Code | Meaning |
| --- | --- |
| `entry` | The pair is in this week's tail and was not already open. |
| `continue` | The pair was open and the gap is still above the median, or it is still in the tail, on the same side. |
| `outside_tail` | Both names have scores, and this pair is not in the tail and was not open. |
| `exited_through_median` | An open pair fell to the median gap or below, and it is not in the new tail. |
| `pass_through_hold` | The open pair would have flipped side. It must sit at hold for a week. |
| `no_bilateral_evidence` | One or both scores are missing. |
| `cross_section_too_small` | Fewer than five pairs have both scores. |
| `flat_gap` | The two scores are equal. |
| `prior_pair_broken` | The stored labels are not a clean buy/sell pair. |
| `earnings_blackout` | One name is inside the weekday pad around earnings. |
| `round_trip_cost` | A passed-in round trip is 10 basis points or more, or is missing from the map. |
| `price_already_ran` | The buy name is already up at least 2 percent over seven calendar days. |

Refusal counts use a second set of codes: `blank_id`, `naive_time`, `date_only`, `empty_text`, `bad_relevance`, `ambiguous_symbol`, `social_not_in_fundamental_score`, `unknown_source`, `low_relevance`, `duplicate_id`, `duplicate_story`.

## Where the bundle comes from

`code/collection` writes that bundle. Finnhub company news is stored as `republisher` text with the feed's own clock, because this path is an aggregator and not a licensed wire. Twelve Data closes, requested in UTC, are the price series. The ranker still does not call either API. It reads the bundle collection writes. Vendor sentiment fields are not the label. The provider note in `reading/research/Market sentiment ranking algorithm/news_providers.md` is the catalogue of where a wider tape can come from.

It does not claim a return. The same research folder is why hold is the default and why the session does not emit an open or a close.
