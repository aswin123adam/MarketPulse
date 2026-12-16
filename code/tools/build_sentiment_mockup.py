"""Build the sentiment-ranker mockup PDF. One-off layout script."""

from reportlab.lib.colors import Color, white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    CondPageBreak,
    HRFlowable,
)

OUT = r"c:\Users\Aswin Muthusamy\MarketPulse\reading\algorithm\sentiment-algorithm-mockup.pdf"

INK = Color(0.12, 0.16, 0.20)
MUTED = Color(0.36, 0.42, 0.46)
NAVY = Color(0.11, 0.22, 0.32)
TEAL = Color(0.10, 0.42, 0.40)
PAPER = Color(0.965, 0.953, 0.925)
ROW = Color(0.945, 0.933, 0.905)
RULE = Color(0.78, 0.75, 0.70)
BUY = Color(0.12, 0.40, 0.32)
SELL = Color(0.55, 0.22, 0.18)

PAGE_W, PAGE_H = letter
LEFT = 0.7 * inch
RIGHT = 0.7 * inch
TOP = 0.78 * inch
BOTTOM = 0.62 * inch
CONTENT_W = PAGE_W - LEFT - RIGHT


def S(name, **kw):
    base = dict(
        fontName="Times-Roman",
        fontSize=10.5,
        leading=14.5,
        textColor=INK,
        alignment=TA_LEFT,
    )
    base.update(kw)
    return ParagraphStyle(name, **base)


STYLES = {
    "kicker": S("kicker", fontName="Times-Bold", fontSize=8.5, leading=11, textColor=TEAL, tracking=0.6),
    "h1": S("h1", fontName="Times-Bold", fontSize=22, leading=26, textColor=NAVY),
    "h2": S("h2", fontName="Times-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=8, spaceAfter=4),
    "h3": S("h3", fontName="Times-Bold", fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=2),
    "body": S("body", spaceAfter=6),
    "small": S("small", fontSize=9, leading=12, textColor=MUTED, spaceAfter=4),
    "cell": S("cell", fontName="Times-Roman", fontSize=8.5, leading=11, textColor=INK),
    "cellb": S("cellb", fontName="Times-Bold", fontSize=8, leading=10.5, textColor=white),
    "stepn": S("stepn", fontName="Times-Bold", fontSize=9, leading=12, textColor=TEAL),
    "stept": S("stept", fontName="Times-Bold", fontSize=10, leading=13, textColor=NAVY),
    "stepd": S("stepd", fontSize=8.5, leading=11.2, textColor=INK),
    "formula": S("formula", fontName="Courier", fontSize=8.5, leading=12, textColor=NAVY),
}


def P(text, style="body"):
    return Paragraph(text, STYLES[style])


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - 0.42 * inch, PAGE_W, 0.42 * inch, fill=1, stroke=0)
    canvas.setFillColor(TEAL)
    canvas.rect(0, PAGE_H - 0.46 * inch, PAGE_W, 0.04 * inch, fill=1, stroke=0)
    canvas.setFillColor(white)
    canvas.setFont("Times-Bold", 8)
    canvas.drawString(LEFT, PAGE_H - 0.27 * inch, "MARKETPULSE")
    canvas.setFont("Times-Roman", 8)
    canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 0.27 * inch, "Sentiment ranker mockup")
    canvas.setFillColor(RULE)
    canvas.rect(0, 0, PAGE_W, 0.38 * inch, fill=1, stroke=0)
    canvas.setFillColor(MUTED)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(LEFT, 0.16 * inch, "Research labels. Not investment advice.")
    canvas.drawRightString(PAGE_W - RIGHT, 0.16 * inch, f"{doc.page}")
    canvas.restoreState()


def zebra_table(headers, rows, widths, font_size=8.5):
    head = [Paragraph(h, STYLES["cellb"]) for h in headers]
    body = []
    for row in rows:
        body.append([Paragraph(str(c), STYLES["cell"]) for c in row])
    table = Table([head] + body, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK),
        ("ALIGN", (0, 0), (-1, 0), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, 0), 0, TEAL),
        ("LINEBELOW", (0, 1), (-1, -2), 0.2, RULE),
    ]
    for i in range(1, len(body) + 1):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ROW))
        else:
            style.append(("BACKGROUND", (0, i), (-1, i), white))
    table.setStyle(TableStyle(style))
    return table


def step_row():
    steps = [
        ("1", "Clean", "Keep a story only if it was readable at the clock, names one firm, and is not a repeat."),
        ("2", "Score", "Lexicon hits become a weight on -1 to +1. Thin evidence stays missing."),
        ("3", "Rank", "Compare the leader with the underdog. Only a wide gap leaves hold."),
        ("4", "Session", "The open and the close stay withheld. A fresh wire is only a log line."),
        ("5", "Table", "One pandas row per symbol. Spark returns the same columns."),
    ]
    cells = []
    width = CONTENT_W / 5
    for number, title, detail in steps:
        inner = [
            P(number, "stepn"),
            Spacer(1, 2),
            P(title, "stept"),
            Spacer(1, 3),
            P(detail, "stepd"),
        ]
        block = Table([[inner]], colWidths=[width - 8])
        block.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), PAPER),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BOX", (0, 0), (-1, -1), 0.4, RULE),
                ]
            )
        )
        cells.append(block)
    row = Table([cells], colWidths=[width] * 5)
    row.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return row


def build():
    doc = BaseDocTemplate(
        OUT,
        pagesize=letter,
        title="How the MarketPulse sentiment ranker works",
        author="MarketPulse",
    )
    frame = Frame(LEFT, BOTTOM, CONTENT_W, PAGE_H - TOP - BOTTOM, id="body", showBoundary=0)
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=header_footer)])

    story = []
    story.append(P("ONE DECISION CLOCK", "kicker"))
    story.append(Spacer(1, 6))
    story.append(P("How the sentiment ranker works", "h1"))
    story.append(Spacer(1, 8))
    story.append(
        P(
            "This mockup follows one weekly clock, 16 December 2026 at 21:00 UTC, "
            "through the code in code/sentiment. A story becomes a score. A sector pair "
            "becomes buy, sell, or hold. The cash open and the close do not become a trade."
        )
    )
    story.append(
        P(
            "The labels are research signals for a universe of one large-cap leader and one "
            "liquid underdog in each sector. They are not investment advice.",
            "small",
        )
    )
    story.append(Spacer(1, 8))
    story.append(step_row())
    story.append(Spacer(1, 12))
    story.append(P("What you hand it", "h2"))
    story.append(
        P(
            "The ranker does not fetch news. You pass a bundle that already has a receipt time, "
            "one symbol, a relevance score, and a source. Seats name the leader and the underdog "
            "in each sector. roll() walks several clocks and carries the previous labels forward. "
            "run() scores a single clock."
        )
    )
    story.append(
        zebra_table(
            ["Input", "Required fields", "Used for"],
            [
                ["News item", "id, received_at, text, one symbol, relevance, source", "The score"],
                ["Seat", "sector, leader, underdog", "The pair that can be labeled"],
                ["Prices", "symbol, time, close", "The 2 percent run-up gate, if you pass them"],
                ["Earnings date", "symbol, announcement date", "The weekday blackout, if you pass it"],
                ["Round trip", "basis points per symbol", "The 10 bp cost gate, if you pass it"],
            ],
            [1.15 * inch, 3.35 * inch, 2.2 * inch],
        )
    )

    story.append(P("1. Clean", "h2"))
    story.append(
        P(
            "A story enters the score only when every gate below is true. A later step cannot "
            "see a story that failed here. A story timestamped after the clock is skipped for "
            "this decision and is not counted as a refusal, because a later clock may still use it."
        )
    )
    story.append(
        zebra_table(
            ["Gate", "Rule", "If it fails"],
            [
                ["Time", "Timezone-aware timestamp. A bare date is refused.", "date_only or naive_time"],
                ["Link", "Exactly one symbol.", "ambiguous_symbol"],
                ["Relevance", "75 to 100.", "low_relevance"],
                ["Source", "filing or wire weight 1. Republisher weight 0.5. Social is out.", "social or unknown_source"],
                ["Repeat", "Same symbol, within 5 weekdays, cosine at least 0.80. Keep the earlier copy.", "duplicate_story"],
            ],
            [0.95 * inch, 4.15 * inch, 1.6 * inch],
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        P(
            "Weekends are not counted in the five-day window. Exchange holidays are not on the calendar. "
            "That is a limit of this implementation, written down so you can change it later.",
            "small",
        )
    )

    story.append(CondPageBreak(220))
    story.append(P("2. Score", "h2"))
    story.append(
        P(
            "Listed words count. not, no, never, neither, nor, and without flip the next listed word. "
            "A contraction such as didn't is rewritten to not first. Hyphens are removed, so write-off "
            "matches writeoff. Words that are not on either list are ignored. A story with no listed word adds no weight."
        )
    )
    story.append(P("Document score = (positive hits - negative hits) / hits", "formula"))
    story.append(Spacer(1, 3))
    story.append(P("Confidence = min(1, hits / 4). Four listed words saturate confidence.", "formula"))
    story.append(Spacer(1, 3))
    story.append(
        P(
            "Weight = confidence x (relevance / 100) x source weight x exp(-ln(2) x age_seconds / 86400)",
            "formula",
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        P(
            "Evidence V is the sum of the weights. The symbol score is the weighted average when V is "
            "at least 0.20. Below that floor the score is missing, not zero. One word, profit, at "
            "relevance 75 weighs 0.1875 and stays missing. The same word at relevance 100 weighs 0.25 and scores +1."
        )
    )
    story.append(P("Worked weight, locked by the tests", "h3"))
    story.append(
        zebra_table(
            ["Story", "Age", "Signed score", "Weight"],
            [
                ["profit profit profit profit", "At the clock", "+1", "1.00"],
                ["loss loss loss loss", "Exactly one day old", "-1", "0.50"],
                ["Combined symbol", "Half-life applied", "+1/3", "1.50 evidence"],
            ],
            [2.5 * inch, 1.6 * inch, 1.3 * inch, 1.3 * inch],
        )
    )
    story.append(Spacer(1, 5))
    story.append(
        P(
            "(1.00 x +1 + 0.50 x -1) / 1.50 = 1/3. A story after the clock is invisible. "
            "A week with no accepted story leaves the score missing. The ranker is not allowed to call that a sell.",
            "small",
        )
    )

    story.append(P("3. Rank the sector pair", "h2"))
    story.append(
        P(
            "Each sector is two names. Both need a score. If either score is missing, both names are hold "
            "with reason no_bilateral_evidence. A loud story about one name does not make the quiet name a sell."
        )
    )
    story.append(
        P(
            "The gap is the absolute difference of the two scores. A z-score inside a two-name sector would "
            "always be +1 and -1 and would throw away the size of the disagreement, so the ranker uses the raw gap."
        )
    )
    story.append(
        zebra_table(
            ["Book", "What happens"],
            [
                ["Fewer than 5 pairs with both scores", "Every name is hold. A tail needs a book."],
                ["5 pairs", "The top 20 percent, rounded half up, opens 1 pair."],
                ["11 pairs", "The same rule opens 2 pairs."],
                ["Equal gaps", "More combined evidence wins. Then sector name A to Z."],
                ["Higher score", "buy. The lower score is sell. A gap of zero stays hold."],
            ],
            [2.7 * inch, 4.0 * inch],
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        P(
            "An open pair stays open while its gap is strictly above the median gap, even if it is no longer "
            "in the new tail. At the median or below, it exits. A buy cannot become a sell on the next clock. "
            "That week is hold, reason pass_through_hold. Only a later week can open the other way."
        )
    )

    story.append(CondPageBreak(360))
    story.append(P("Sample table from widest_gap.json", "h2"))
    story.append(
        P(
            "Five pairs. Every leader is four counts of profit and every underdog is four counts of loss, "
            "so every score is +1 or -1 and every gap is the same size. The tie goes to the pair with the "
            "most evidence. Sector A, relevance 100, is the only buy and the only sell. The session on this "
            "file is withhold, and monitor is true because the wires are fresh."
        )
    )
    sample = [
        ["AL", "A", "leader", "+1.00", "1.00", "buy", "entry"],
        ["AU", "A", "underdog", "-1.00", "1.00", "sell", "entry"],
        ["BL", "B", "leader", "+1.00", "0.90", "hold", "outside_tail"],
        ["BU", "B", "underdog", "-1.00", "0.90", "hold", "outside_tail"],
        ["CL", "C", "leader", "+1.00", "0.85", "hold", "outside_tail"],
        ["CU", "C", "underdog", "-1.00", "0.85", "hold", "outside_tail"],
        ["DL", "D", "leader", "+1.00", "0.80", "hold", "outside_tail"],
        ["DU", "D", "underdog", "-1.00", "0.80", "hold", "outside_tail"],
        ["EL", "E", "leader", "+1.00", "0.75", "hold", "outside_tail"],
        ["EU", "E", "underdog", "-1.00", "0.75", "hold", "outside_tail"],
    ]
    story.append(
        zebra_table(
            ["Symbol", "Sector", "Role", "Score", "Evidence", "Label", "Reason"],
            sample,
            [0.85 * inch, 0.7 * inch, 0.95 * inch, 0.75 * inch, 0.9 * inch, 0.7 * inch, 1.85 * inch],
        )
    )
    story.append(Spacer(1, 5))
    story.append(
        P(
            "Command: python -m sentiment code/examples/widest_gap.json. "
            "That print is a pandas DataFrame, one row per symbol. Add --json for the same result as a document.",
            "small",
        )
    )

    story.append(P("Gates that force the whole pair to hold", "h2"))
    story.append(
        P(
            "One blocked name blocks both. The book is not allowed to keep a single leg. "
            "Prices and costs you do not pass are not invented."
        )
    )
    story.append(
        zebra_table(
            ["Gate", "When it fires", "Reason"],
            [
                ["Earnings", "Two weekdays before the announcement through one weekday after.", "earnings_blackout"],
                ["Cost", "Round trip at or above 10 basis points, or missing from a map you did pass.", "round_trip_cost"],
                ["Run-up", "The buy name is already up at least 2 percent over seven calendar days.", "price_already_ran"],
            ],
            [1.1 * inch, 4.35 * inch, 1.25 * inch],
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        P(
            "A decline in the sell name does not block the pair. The 2 percent band is a choice of this "
            "implementation. The papers say to stand aside after the price has already jumped, and they do not publish the cutoff.",
            "small",
        )
    )

    story.append(P("4. The session stays withheld", "h2"))
    story.append(
        P(
            "Every clock returns session action withhold. That covers the cash open and the close. "
            "Overnight news is already in the pre-open print, a wire is absorbed in seconds, and most of "
            "the closing-auction move is gone within a few hundred milliseconds. The leftover is about the size of the spread."
        )
    )
    story.append(
        P(
            "monitor is true when an accepted wire is less than 90 minutes old and, if you passed prices, "
            "the move since that wire is under 2 percent. With no prices, a fresh wire still sets the log line. "
            "The log line is not a trade."
        )
    )

    story.append(CondPageBreak(280))
    story.append(P("Reason codes you will see on a row", "h2"))
    story.append(
        zebra_table(
            ["Code", "Meaning"],
            [
                ["entry", "The pair is in this week's tail and was not already open."],
                ["continue", "The pair was open, still on the same side, and the gap is still above the median or still in the tail."],
                ["outside_tail", "Both names have scores. This pair is not in the tail and was not open."],
                ["exited_through_median", "An open pair fell to the median or below, and it is not in the new tail."],
                ["pass_through_hold", "The open pair would have flipped side. It sits at hold for a week."],
                ["no_bilateral_evidence", "One or both scores are missing."],
                ["cross_section_too_small", "Fewer than five pairs have both scores."],
                ["flat_gap", "The two scores are equal."],
            ],
            [2.15 * inch, 4.55 * inch],
        )
    )

    story.append(P("5. The table you deploy", "h2"))
    story.append(
        P(
            "labels_frame() is the gold table: as_of, symbol, sector, role, score, evidence, label, reason, "
            "session_action, and monitor. The session columns repeat on every row so a Delta write has one grain."
        )
    )
    story.append(
        P(
            "On Databricks, sentiment.spark.score_decision(news, seats, as_of) filters the Spark news table "
            "to the clock and the seated symbols, calls the same run(), and returns a Spark DataFrame with those columns. "
            "The rank is one cross-section, so it runs on that filtered batch rather than as a shuffled join. "
            "Use the PySpark that is already on the runtime. Do not pip-install a second Spark onto the cluster."
        )
    )
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=0.4, color=RULE, spaceBefore=2, spaceAfter=8))
    story.append(P("What this mockup is not", "h3"))
    story.append(
        P(
            "It does not fetch a wire. It does not claim a return. Hold is the default because the published "
            "daily news edge is about the size of a 10 basis-point round trip, and the multi-week piece is mostly "
            "an earnings week that this ranker blacks out. Change a threshold in code/sentiment/spec.py, then "
            "update reading/algorithm/ so this picture stays true."
        )
    )
    story.append(
        P(
            "Code: code/sentiment. Manual: reading/algorithm/. Sample: code/examples/widest_gap.json. "
            "Constants and the effect of moving each one: reading/algorithm/how-to-change-it.md.",
            "small",
        )
    )

    doc.build(story)


if __name__ == "__main__":
    build()
