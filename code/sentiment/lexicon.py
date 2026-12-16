"""Finance polarity lists and the document score they produce.

The lists are a starter lexicon in the spirit of a finance dictionary:
words such as "liability" or "tax" are absent because they are ordinary
in a filing. Replace either set, or pass another Lexicon into run().
A word cannot sit in both sets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_TOKEN = re.compile(r"[a-z]+")
_NEGATIONS = frozenset({"not", "no", "never", "neither", "nor", "without"})

POSITIVE = frozenset(
    {
        "approval",
        "approved",
        "awarded",
        "beat",
        "beats",
        "beaten",
        "breakthrough",
        "buyback",
        "dividend",
        "expand",
        "expansion",
        "gain",
        "gains",
        "growth",
        "outperform",
        "outperformed",
        "profit",
        "profits",
        "profitable",
        "raised",
        "raises",
        "repurchase",
        "resilient",
        "strong",
        "stronger",
        "surge",
        "surged",
        "upgrade",
        "upgraded",
    }
)

NEGATIVE = frozenset(
    {
        "bankruptcy",
        "breach",
        "decline",
        "declined",
        "declining",
        "default",
        "delay",
        "delayed",
        "disappointing",
        "disappointment",
        "downgrade",
        "downgraded",
        "fraud",
        "halt",
        "halted",
        "impairment",
        "insolvency",
        "investigation",
        "lawsuit",
        "layoff",
        "layoffs",
        "litigation",
        "loss",
        "losses",
        "miss",
        "missed",
        "misses",
        "penalty",
        "plunge",
        "plunged",
        "probe",
        "probes",
        "recall",
        "restatement",
        "shortfall",
        "slump",
        "subpoena",
        "suspended",
        "warning",
        "weak",
        "weakness",
        "writedown",
        "writeoff",
    }
)


@dataclass(frozen=True)
class Lexicon:
    positive: frozenset[str]
    negative: frozenset[str]

    def __post_init__(self) -> None:
        overlap = self.positive & self.negative
        if overlap:
            joined = ", ".join(sorted(overlap))
            raise ValueError(f"words listed as both positive and negative: {joined}")

    def polarity(self, text: str) -> tuple[float, int] | None:
        """Return (score in [-1, 1], hit count), or None when no listed word appears."""
        tokens = tokenize(text)
        positive = 0
        negative = 0
        for index, token in enumerate(tokens):
            if token in self.positive:
                kind = "positive"
            elif token in self.negative:
                kind = "negative"
            else:
                continue
            if index > 0 and tokens[index - 1] in _NEGATIONS:
                kind = "negative" if kind == "positive" else "positive"
            if kind == "positive":
                positive += 1
            else:
                negative += 1
        hits = positive + negative
        if hits == 0:
            return None
        return (positive - negative) / hits, hits


def tokenize(text: str) -> list[str]:
    lowered = text.lower().replace("n't", " not ").replace("-", "")
    return _TOKEN.findall(lowered)


DEFAULT_LEXICON = Lexicon(POSITIVE, NEGATIVE)
