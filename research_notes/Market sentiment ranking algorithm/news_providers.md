# News sources for the sentiment score

A catalogue of places that can supply global and market news into the MarketPulse sentiment scorer, split into free access and paid access. Written 14 December 2026 so it can be read without the chat that produced it.

This note sits beside the scoring, ranking, day-trade, and evaluation notes in the same folder, and beside the report at `reports/Market sentiment ranking algorithm.md`. Those documents decide how a score becomes a weekly buy, sell, or hold label. This document decides where the text comes from.

Prices and limits were read from the vendor’s own page on 14 December 2026 unless a row names an earlier check date. Plans change. A dollar figure here is a list price on that date, not a quote.

## What the scorer can accept

The ranking research treats a gold stream as a feed that already existed at the decision, with two fields the join cannot invent later: a receipt time, and a link to one firm. Human label sets such as Financial PhraseBank are the ruler used to train and calibrate a scorer. They are not a live tape.

Four clocks get confused in vendor marketing, and only one of them is safe to join to a return:

- When the fact happened.
- When this feed could have been read (receipt, acceptance, or first-seen time).
- When the publisher says the article was published, which can be backdated.
- When the score was computed. If the model finishes after receipt, a live run credits the processing time.

A feed that returns a headline, a keyword hit, or a snippet delayed by 12 or 24 hours can still fill a prototype. It cannot be the tape behind a weekly rank that claims to be point-in-time. Vendor sentiment, when a provider attaches one, is an extra feature. The algorithm scores the text itself. A vendor score that was fit to later prices is a look-ahead channel and stays out of the fundamental score.

The practical split used below is:

- **Side channel.** Broad, cheap, and good for coverage checks and for seeing whether a name is in the news. Keyword match, document-level tone, or a delayed snippet.
- **Market feed.** A story is tied to a ticker or an entity, often with a vendor sentiment field. Usable for a research prototype if the licence allows the use and the timestamp is the time the item became available.
- **Licensed wire.** Receipt time, entity id, and a contract. This is the input the ranking report treats as the gold stream. None of these publish a self-serve price.

## Where to start

Prototype on GDELT plus either Marketaux or NewsAPI.ai. Use SEC EDGAR as the US filing clock, not as global news. Move to RavenPack, LSEG machine-readable Reuters, or Dow Jones when the weekly rank needs a receipt timestamp and an entity id. Compute sentiment in MarketPulse. Keep any vendor score in its own column so it can be compared, not trusted.

Hold is still the default label from the ranking note. A richer news feed does not by itself justify a buy or a sell, and it does not justify an open or close hint. The day-trade note withholds those hints because the leftover after the pre-open and the closing auction is a few basis points.

## Free and freemium global news

These cover many countries and languages. Company links are weaker than on the market APIs.

### GDELT DOC 2.0

Free, with a citation. A reading of the project’s terms on 8 December 2026 describes the datasets as available for unlimited academic, commercial, and governmental use without a fee, provided the project is cited and linked. There is no paid tier and no API key.

GDELT is a global event archive, commonly described as updating about every 15 minutes, drawing on a very large source list. Tone is a document score, on the order of −100 to +100, from a dictionary. The match is keyword text. There is no entity identifier. The DOC API returns metadata and a link, not the article body, so a scorer still has to fetch the page, and that fetch has its own timestamp and its own rights problem.

Use it to see whether the world is talking about a name or a theme. Do not treat a GDELT hit as a receipt-time, single-firm event.

### NewsAPI.ai, operated by Event Registry

Free plan: 2,000 tokens, granted once, no card. They do not expire until they are used. One token is one search of the last 30 days and returns up to 100 articles, so the free pool is up to about 200,000 recent articles, or fewer if the calls are event searches (those cost more tokens). Free access is the last 30 days.

Paid plans, read on the vendor’s plans page on 14 December 2026:

| Plan | Price | Tokens per month |
| --- | --- | --- |
| 5K | $90 | 5,000 |
| 10K | $150 | 10,000 |
| 20K | $220 | 20,000 |
| 50K | $400 | 50,000 |
| 100K | $700 | 100,000 |
| 200K | $1,300 | 200,000 |
| 500K | $3,000 | 500,000 |

Archive searches cost more tokens than a search of the last 30 days. Historical data since 2014 is on the paid plans. Extra tokens above the cap, if the account allows them, are $0.015 each. Unused monthly tokens do not carry over.

The vendor states 150,000 or more news outlets and 50 or more languages, with full article text, disambiguated entities, sentiment, categories, duplicate detection, and clustering of articles into events. The October 2026 terms, as read in a 6 November 2026 comparison of news providers, allow processing with AI systems on Event Registry’s side and say the vendor does not grant or broker publisher rights. Raw redistribution is barred. That written clause is better than silence. It is not a licence from each publisher.

This is the strongest self-serve global feed in the set for a scorer that needs body text and an entity, short of a licensed wire.

### NewsAPI.org

This is a different company from NewsAPI.ai.

Developer plan, read 14 December 2026: $0, 100 requests a day, articles delayed 24 hours, search limited to the past month, CORS only for localhost. The plan is for development and testing. It cannot be used in staging or production, including an internal production run. No extra requests can be bought on this plan.

Business: $449 a month, 250,000 requests, new articles in real time, search back five years. Advanced: $1,749 a month, 2,000,000 requests, a 99.95 percent uptime SLA. Yearly billing is listed at a 20 percent discount. Enterprise is custom and adds clustering and extra enrichment. The vendor states that full article content is not included on any plan. Each result has a URL.

Useful as a headline index. A sentiment model still needs the body from somewhere else, and fetching that URL is a separate rights question.

### The Guardian Open Platform

Developer key: free for non-commercial use, up to 1 call per second and 500 calls per day, with access to article text and to more than 1.9 million pieces. The access page lists student work, hackathons, and nonprofit apps as the intended free use.

Commercial key: price depends on usage. The same page lists model training and text and data mining as commercial uses.

This is one publisher, in English, with real article text and tags. It is a clean sample for building and checking a scorer. It is not a world wire and it will not cover a US sector leader that the Guardian did not write about.

### NewsData.io

Figures below come from the vendor pricing page as it appeared in search on 14 December 2026, and from a comparison dated 7 October 2026 that cited the vendor’s own pages. They were not re-read as a full pricing render in this session.

Free: about 200 API credits a day, data delayed 12 hours, access to roughly the past 48 hours, on the order of 1 to 10 articles per credit. The vendor’s free plan mentions AI tags and sentiment.

Basic: about $199.99 a month, 20,000 credits, real-time availability, about six months of history, up to about 50 articles per credit.

The vendor states 100,000 or more sources, 206 countries, and 89 languages, which is the widest country count in this catalogue. Confirm the commercial-use line on the live page before a prototype leaves a laptop. Sentiment here is the vendor’s tag. Store it beside the text. Do not use it as the MarketPulse label.

### GNews

Figures from the vendor’s own comparison article, checked 7 October 2026.

Free: 100 requests a day, up to 10 articles each, 12-hour delay, 30 days of history. The free subscription is for development, testing, and non-commercial projects. Full content is not on the free plan.

Essential: about €49.99 a month, or about €39.99 a month billed yearly. That plan is described as 1,000 requests a day, real-time articles, commercial use, history from 2020, and full content. Higher tiers are Business and Enterprise.

Coverage stated by the vendor: 80,000 or more sources, 41 languages, 71 countries. Sources are described as verified publishers. This is a general news API. It does not tag a US ticker as a first-class key.

### Webz.io

A vendor blog in September 2026 describes $5 of recurring monthly credit, with no card, spent against the production news and web APIs. After the credit, use is pay as you go.

The same material says the news API returns extracted article text plus summaries, entities, sentiment, topics, source information, and duplicate-detection fields, and that coverage is more than 3.5 million news articles a day from more than 300,000 news sites, 170 or more languages, and 200 or more countries. A separate news-search endpoint returns passages for natural-language queries.

A November 2026 comparison noted that Webz publishes more than one source count on the same product and that AI permission is not a single clear clause. There is a per-post `ai_allow` style flag in that comparison’s reading. Treat Webz as a broad crawl with full text, and read the current terms before storing bodies.

### Mediastack

Included because it appears on every 2026 roundup, not because it is a good tape. Comparisons dated 7 October 2026 list a free plan of about 100 calls a month, delayed, non-commercial, and a first paid plan near $24.99 a month. Coverage is described as 7,500 or more sources and 13 languages, which is narrow next to NewsData.io or NewsAPI.ai. Full text was not clearly documented. Skip it unless a specific source on that list is required.

## Market news with a company or a ticker

These are closer to a stock score because a story can name a company. Check whether the time field is publication time or the time the vendor first stored the item. Publication time can precede the moment a trader could have read the feed.

### Marketaux

Read from marketaux.com/pricing on 14 December 2026.

| Plan | Monthly price | If billed yearly | Requests per day | Articles per request |
| --- | --- | --- | --- | --- |
| Free | $0 | $0 | 25 | 3 |
| Basic | $29 | $24 | 2,500 | 20 |
| Standard | $49 | $41 | 10,000 | 50 |
| Pro | $99 | $83 | 25,000 | 100 |
| Pro 50K | $199 | $166 | 50,000 | 100 |

Every plan lists global market news, 200,000 or more entities, 5,000 or more news sources, 80 or more markets, and 30 or more languages. Entity statistics, the rolled-up score per name, start being useful at Standard, which allows entities on the stats request. Free and Basic list zero entities per stats request.

Independent readings of the documentation on 18 November 2026 and 12 December 2026 say each matched entity carries a sentiment score from −1 to +1. Relevance on that API is the match to the query, and it is empty when there is no query. The body returned is a title, description, and snippet, not the full article. Older roundups that still say “100 free requests a day” are stale. The page on 14 December 2026 says 25.

This is the cheapest self-serve feed that is both global and attached to companies. It is a market feed for a prototype. It is not a licensed wire, and the snippet is a thin input for a transformer.

### Alpha Vantage

Premium page read 14 December 2026. The free key allows 25 requests a day. Premium starts at $49.99 a month for 75 requests a minute, then $99.99, $149.99, $199.99, and $249.99 a month for 150, 300, 600, and 1,200 requests a minute. Annual prices are $499, $999, $1,499, $1,999, and $2,499, described as two months off. The page says there is no overage charge.

The premium page does not itemise endpoints. A comparison that read the documentation on 26 November 2026 marks `NEWS_SENTIMENT` as a premium function. That endpoint returns a sentiment label and score per article and per ticker, plus a relevance score from 0 to 1 and a summary. Five labels run from bearish to bullish.

Use it when the universe is mostly US listings and the budget is one premium key. The summary is not a filing and not a wire. Do not train the ranker on the vendor’s sentiment label and then score the ranker on the same next-day return.

### Tiingo

Pricing page content as returned on 14 December 2026.

Starter is $0. The stated caps are on the order of 50 requests an hour, 1,000 a day, and 500 unique symbols a month, with about 1 GB of bandwidth. Power is $30 a month for an individual, or $300 a year. Internal commercial use is $50 a month, or $499 a year. Power raises the caps to about 10,000 requests an hour, 100,000 a day, and the full symbol list, with about 40 GB. Redistribution is a separate enterprise conversation.

The news API is included. The page says it allows three months of queryable history and data going forward. Longer history, up to 15 years, is a sales request. Every self-serve plan is marked internal use only.

Tiingo is a convenient place to hang news next to prices for a personal research run. The three-month window is too short for the evaluation note’s minimum of about 1,000 decision days. A walk-forward test needs the enterprise history, or a different archive.

### Finnhub

Pricing page read 14 December 2026.

Free: $0, 60 API calls a minute, company news with one year of history and real-time updates. The fundamental-data coverage line on that free column is US. The licence line says personal use.

All-in-one: $3,500 a month, billed annually. Market-data limit 900 calls a minute, fundamental limit 300. Company news and press releases go to 20 years. Fundamental coverage becomes global. Social sentiment sits in the paid alternative-data block. The licence line on this column also says personal use.

A November 2026 reading of the company-news docs said the free company-news endpoint is North American names. The pricing page itself shows “company news” on the free plan and “coverage: US” under fundamental data. Those two lines are not the same claim. Confirm the symbol list on a free key before relying on it for a non-US name.

Finnhub is a reasonable free US headline tape for a personal experiment. The expensive plan does not, on the pricing table, become a licence to show the news or to ship a product. Written approval would have to say so.

### EODHD

Not re-fetched as a full pricing page on 14 December 2026. A comparison dated 7 October 2026, which said it had read vendor pages that day, lists a free package of about 20 API calls a day and an All-World plan at $19.99 a month ($199 a year). News calls were described as costing 5 credits each. The same family of comparisons says personal plans are personal, internal business use was listed near $399 a month, and display is on request. Articles are described as title, text, and a sentiment field.

Treat the $19.99 figure as a dated list price, and open the live page before paying. If the text is actually included, EODHD is more useful to a scorer than Marketaux’s snippet, at the cost of a less clear global entity model.

### Massive, formerly Polygon

The pricing page fetched on 14 December 2026 lists a Benzinga dataset add-on at $99 a month. It also lists other add-ons at $99 and NYSE order imbalances at $49. The base stocks-plan prices did not render in that fetch. A benchmark that read the docs on 18 November 2026 said news is included on every stocks plan, Basic keeps about two years of history, Starter and above keep a longer history, the feed updates hourly, and self-serve plans are individual use. That benchmark cited Stocks Advanced at $199 a month and a business plan at $2,499 a month for commercial use. Those two dollar figures were not on the page fragment read on 14 December 2026, so they stay marked as 18 November 2026.

Each article can carry per-ticker insights: a positive, negative, or neutral label and a sentence of reasoning. There is not a numeric score on that description.

Hourly refresh cannot support an open or a close hint. The day-trade note already withholds those hints. An hourly tape is also a weak daily rank, because news that hits at 10:00 and news that hits at 15:30 land in the same snapshot. Individual-use terms block a product.

## Licensed wires, price on request

These are the feeds a point-in-time rank is built on. None of them publish a self-serve price. Product facts below come from vendor pages and from comparisons dated October and November 2026. They are not quotes.

### RavenPack

News analytics gives one record per entity in a story. The vendor describes on the order of 40,000 sources, 12 million named entities, and more than 7,000 event topics, in 13 languages. Named inputs include Dow Jones, the Wall Street Journal, Barron’s, MT Newswires, and Benzinga. WRDS lists Dow Jones, Full, and Web editions from 1 January 2000, updated monthly. Delivery is a dataset builder, a REST API, or Snowflake, on demand or as a stream.

The fields the scorer needs are the ones the 2020 user guide defines. `TIMESTAMP_UTC` is when the item hit RavenPack, to the millisecond. `EVENT_START_DATE_UTC` can be the next day, so joining on the event date assigns the story to a price that can precede the news. Relevance runs from 0 to 100. Values above 75 are “significantly relevant.” Novelty is days since a similar event. Event sentiment in the current analytics edition is on [−1.00, +1.00]. Older 0–100 files still circulate. A filter written for one scale will not work on the other.

Current event sentiment is an expert score over event categories and magnitudes. Composite sentiment was fit to intraday moves of large-cap names and is a different object. The ranking research keeps composite sentiment and the two-hour volatility score out of the fundamental channel.

There is no public price. On 26 November 2026 the vendor’s pricing URL was their own 404, and the call to action was a trial form that asks for a business email. Third-party pages that mention $50 or $100 a month are describing a different Bigdata.com product, not RavenPack Analytics. A quote depends on history, delivery, and whether the use is internal research, display, or a signal that is resold. Dow Jones text inside the feed carries Dow Jones terms as well.

### LSEG Machine Readable News

This is the Reuters path. There is no free Reuters news API.

The product page describes structured headlines, stories, and metadata from Reuters and third-party wires, with streaming and an archive of textual news back to 1996. News analytics, a separate layer, covers sentiment, relevance, and novelty, with history from 2003 and on the order of 40,000 companies, focused on equities and on commodities and energy. A 2024 fact sheet describes the feed as normalised and point-in-time.

`firstCreated` is when the item first appeared. `versionCreated` is when this version was received. A correction keeps the first time and advances the version time. A delete is a message the application has to apply. A warehouse that ignores deletes keeps a withdrawn story. A backtest that keys on version time dates the story at the correction.

Packages are sales-led. The licence is a contract. Language coverage and the third-party source count are not clearly published as a single number.

### Dow Jones Factiva and Newswires

The developer site, as read for a 6 November 2026 comparison, lists 33,000 or more sources and 30 languages, and “30 or more years” of content. A January 2026 release counts a smaller set, 8,000 or more sources, as licensed for GenAI applications such as conversational tools, summarisation, and research assistants. Training is not what that release names. The two counts should not be merged.

Factiva is an archive plus a newswire, delivered by API, custom feeds, or file transfer. Factiva Sentiment Signals, the Newswires real-time APIs, and a GenAI variant are separate documents on the developer site. Pricing is contact sales.

For a scorer, Dow Jones text inside RavenPack and Dow Jones text through Factiva are related but not interchangeable. The contract says which timestamps, which history, and which downstream uses are allowed.

### Bloomberg

Terminal news and the event-driven data licence. A 2025 academic set of Bloomberg articles on four mega-caps could release URLs only. The articles stayed behind the terminal. There is no developer free tier and no public price in this pass.

Bloomberg is a real wire. It is a poor public dataset. A MarketPulse experiment cannot cite a Bloomberg body it is not licensed to store.

### Benzinga

An in-house US equity and macro newswire. The product page, as read for the scoring note, describes history from 2010, delivery by REST, TCP, or RSS, and a vendor claim of about 130 to 160 full articles plus 600 to 900 real-time headlines a day. Coverage is described as the Wilshire 5000, TSX, and a further list of popular tickers. Those volume numbers are the vendor’s, not an audit.

Direct licensing is quoted. The published dollar path on 14 December 2026 is the Massive add-on at $99 a month, which is a resale of Benzinga stories under Massive’s individual-use terms, not the same contract as a direct Benzinga display licence. A November 2026 product reading says the direct feed is full text meant to be embedded, with created, updated, and deleted actions on the stream.

Benzinga is a usable US tape. It is a weak global tape. Sentiment is not the core feed in every description. Some pages treat sentiment as a separate add-on. Score the text. Do not assume a sentiment field is present.

### LexisNexis Nexis Data+

A licensed archive mixed with web news, blogs, and broadcast transcripts. The vendor’s own pages, as collected on 6 November 2026, cite source counts of about 36,000, 40,000, 80,000, and 100,000, without one definition of “source.” History is described in decades. Delivery is an API plus bulk. Price is a conversation with a data consultant.

The rights depend on the strand. A licensed article and a crawled web page in the same response are not the same object. Ask which strand a record came from before storing it.

## Free sources that are not news APIs

**SEC EDGAR.** The structured-disclosure RSS is free. It is an authoritative index of US filings, updating on a weekday schedule, and the acceptance time is the receipt time that matters. A 10-K or 8-K is a primary document. It is not global news, and it does not cover a London or Tokyo listing. The scoring note keeps filings as their own channel, with their own half-life, because filing tone and a wire headline do not mean the same thing. Loughran–McDonald negative tone on 10-Ks had a filing-window link in the original sample and lost it once the sample was extended through 2019. A machine-learning tone still explained filing-date returns in that later work. EDGAR belongs in the pipeline as a US filing channel, scored separately.

**Central banks and statistics offices.** Federal Reserve, ECB, Bank of England, and Bank of Japan press RSS feeds are free macro text. They move the market. They do not name one of the two stocks in a sector pair. The ranking note already refuses to turn a market-wide mood piece into a single-name label. Store this stream as a macro context flag, not as a ticker score.

**Press-release originators.** Business Wire, PR Newswire (Cision), and GlobeNewswire are where a large share of corporate headlines start. Aggregators then copy them, and a novelty filter that cannot see the copies will count one release many times. Headline RSS from these wires is often public. A machine feed of the full release, with a stable id, is a licence. For a scorer, one copy of the release at the originator’s first time beats forty republished copies.

## What not to use as the tape

Keyword archives and hourly aggregators can sit beside the gold stream. They should not replace it.

- A public put-call ratio, raw cashtags, and general-web social are side channels. Tweet-level finance labels are much harder than newswire sentences, and the ranking research does not treat them as the input of record.
- Google News has no supported research API for this use. Scraping it is a terms problem and a timestamp problem.
- Bing News Search was retired with the Bing Search APIs on 11 August 2025. Pages that still recommend it are stale.
- Training a classifier on the sign of the next return, then calling the output “sentiment,” mixes the headline with everything else that moved the price. The evaluation note flags that design as look-ahead even when the article split is chronological.
- Joining on a calendar date, or on an event date that is not the receipt time, assigns the story to a price that can already contain it.

## How this plugs into the weekly rank

The scoring note’s production score is a confidence-weighted average on roughly −1 to +1, with an evidence mass, built only from items available at the decision. Channels stay separate: filings, primary wire, republishers, social. A channel with no items stays missing. Filling the gap with zero would claim that the evidence was neutral.

Mapped onto the providers in this note:

| Channel | Prototype source | Gold-side source | Half-life role |
| --- | --- | --- | --- |
| US filings | SEC EDGAR | SEC EDGAR | Own channel. Filing tone is not a headline. |
| Primary wire | Marketaux or NewsAPI.ai entities, knowing the limits | RavenPack, LSEG MRN, or Dow Jones | Daily score, about a one-day half-life, materialised on a pre-registered clock. |
| Global context | GDELT or NewsAPI.ai events | The same wires where they carry non-US entities | A flag, not a single-name score, unless the entity link is one firm. |
| Social | Leave out of v1 | Leave out of v1 | Cashtag accuracy is too low to sit in the fundamental score. |

The weekly ranker then takes the wire channel, forms the gap between the sector leader and the liquid underdog, and emits buy and sell only in the tail. Everything else is hold. An earnings blackout still forces hold around the announcement. A story whose price has already jumped does not become a buy.

Open and close hints stay withheld. None of the free or self-serve feeds in this catalogue are fast enough, or clean enough, to change that. The measured wire reaction in the day-trade note is about five seconds, and the closing auction is mostly gone within 300 milliseconds. An API that updates every hour, or that delays the free tier by 12 or 24 hours, is a different product from that window.

## Licence checks before a key is used in a run

Several plans that take a credit card are still personal or internal use. Paying does not create a right to show headlines in a product or to redistribute the text.

Confirm these in writing for whichever feed is chosen:

1. Is the time field the moment the item could have been read, and are later edits a new version rather than a silent overwrite?
2. Is the company link stable through renames, spinoffs, and ticker reuse, or is it today’s ticker pasted onto old text?
3. May the text be stored for research, scored by a model, and kept after the subscription ends?
4. May derived scores be shown to someone other than the account holder?
5. What must be deleted on cancel, including backups?
6. Which sources in a “global” plan are actually licensed, and which are crawled pages that can disappear?

NewsAPI.ai is the only crawled API in this pass whose published terms were found to mention AI processing, and even there the vendor does not grant publisher rights. The Guardian’s standard free terms are non-commercial, and the commercial tier is where model training is listed. Finnhub’s $3,500 plan still says personal use on the pricing table. Tiingo’s self-serve plans say internal use only.

## A minimum honest test still needs history

The evaluation note’s floor is on the order of 1,000 decision days, walk-forward, with the rule frozen before the test window, scored against prior-day return and against the historical drift of the event category. Three months of Tiingo news, 30 days of a NewsAPI.ai free key, and one year of free Finnhub headlines do not meet that floor.

A prototype can be built on the free tiers to prove the join, the entity filter, and the decay. A claim that the weekly gap beats a baseline has to wait for an archive: RavenPack or LSEG history, NewsAPI.ai’s paid archive back to 2014, or a vendor history of similar length, stored as it arrived. A three-month paper trade is a plumbing test. It is not the ship test.

## Sources and check dates

Read directly on 14 December 2026:

- Marketaux pricing, https://www.marketaux.com/pricing
- NewsAPI.org pricing, https://newsapi.org/pricing
- NewsAPI.ai plans, https://newsapi.ai/plans
- Finnhub pricing, https://finnhub.io/pricing
- Alpha Vantage premium, https://www.alphavantage.co/premium/
- Massive pricing, https://massive.com/pricing (Benzinga add-on at $99 a month; base stocks prices did not render)
- Guardian Open Platform access, https://open-platform.theguardian.com/access/
- Tiingo pricing, https://www.tiingo.com/about/pricing

Dated readings used where the live page was not fully re-fetched:

- GDELT terms, as listed on 8 December 2026 in a news-API price survey
- NewsData.io and GNews plan numbers, vendor pages as cited on 7 October 2026
- EODHD free tier and $19.99 All-World price, comparison dated 7 October 2026
- Massive hourly news refresh and stocks-plan shape, benchmark dated 18 November 2026
- Alpha Vantage `NEWS_SENTIMENT` marked premium, documentation reading dated 26 November 2026
- RavenPack scale, sources, and the absence of a public price, vendor pages and a 26 November 2026 check
- LSEG machine-readable news, Dow Jones Factiva counts, Benzinga product claims, and LexisNexis source-count drift, vendor pages as collected for comparisons dated 6 November 2026 and in the scoring note

Related MarketPulse notes:

- `research_notes/Market sentiment ranking algorithm/sentiment_scoring.md`
- `research_notes/Market sentiment ranking algorithm/ranking_decisions.md`
- `research_notes/Market sentiment ranking algorithm/daytrade_timing.md`
- `research_notes/Market sentiment ranking algorithm/evidence_evaluation.md`
- `reports/Market sentiment ranking algorithm.md`
