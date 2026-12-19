# Semiconductor Supply Chain Tracker

**Live demo:** https://semiconductor-supply-chain-tracker-78e9lyagoywgjj6xvitqcs.streamlit.app/

A Streamlit dashboard that follows the AI chip supply chain as one connected system,
from the companies that build chipmaking machines to the hyperscalers that buy the
chips. It also tracks the macro, news, policy and geopolitical factors that move the
chain, and includes a documented backtest of a simple sector signal.

> **Analysis tool only, not investment advice.** News, sentiment, event reactions
> and geopolitical data are shown as historical context. They are not trading signals
> or conflict forecasts. Past backtest results don't guarantee future performance.

## What it does, in plain English

This dashboard follows the AI chip industry as one connected supply chain. Companies that build chipmaking machines sell to the factories that make the chips; the factories make chips for the companies that design them; memory makers supply the same servers; and big tech companies buy all of it for their data centers. When one link has a shock, such as a bad earnings report, a new export rule or tension around Taiwan, the dashboard shows how far it travels down the chain. It uses free data only (Yahoo Finance and GDELT) and is an analysis tool, not investment advice.

New to finance terms? Every one used in the app is explained in the [Glossary](#glossary) below and on the app's **About & glossary** page.

## Why the chain and Taiwan matter for AI

Every AI model runs on chips that pass through a short, concentrated chain:

1. **Equipment makers** (ASML, AMAT, LRCX, KLAC) build the lithography, deposition,
   etch and inspection tools. ASML is the only supplier of EUV lithography machines.
2. **Manufacturers / foundries** (TSM, INTC, GFS) turn designs into silicon. TSMC
   makes nearly all of the world's leading-edge AI chips, mostly in Taiwan.
3. **Chip designers** (NVDA, AMD, AVGO, QCOM) design the GPUs and custom accelerators.
4. **Memory** (MU) supplies the high-bandwidth memory stacked next to each AI chip.
5. **Big buyers** (MSFT, GOOGL, AMZN, META) spend tens of billions a year on data
   centers, and that spending is what pays for every link upstream.

On the side are **AI power suppliers** (VST, CEG), because data centers need huge
amounts of electricity.

Because so much leading-edge manufacturing sits in Taiwan, tension between Taiwan and
China, US export controls and tariffs can hit the whole chain at once.

## The "connected chain" idea

Most stock dashboards treat tickers one at a time. This one treats the semiconductor
industry as a **chain**, where a move, an earnings report or a geopolitical shock in
one link spreads to the others. Every page comes back to that idea:

- the Overview strip colors each link by its 1-month move, so you can see which part of
  the chain is leading or lagging;
- the Drivers page measures how closely each link follows big tech's spending;
- the Chain dynamics page tests whether one link moves before the others, and simulates
  how a one-day shock to one company ripples down the chain;
- the earnings ripple heatmap shows how the rest of the chain reacts when one link reports;
- the Taiwan exposure table shows which links fall hardest when TSMC falls.

## Run it on a Mac

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

It needs Python 3.11 or newer and no API keys. Prices come from Yahoo Finance through
`yfinance`, and global news comes from the free GDELT DOC 2.0 API.

To re-run the backtest on its own and refresh `data/backtest_results.csv`:

```bash
python -m src.backtest
```

## The pages, in plain English

1. **Overview.** A short "This week in the chain" summary written from the data with
   fixed rules (leader and laggard, biggest mover, chips vs the S&P 500, the signal,
   VIX and headline volume). Below it, a banner says whether the sector looks Hot, Neutral or Cooling, with
   each vote shown. Below it are a strip of the chain colored by 1-month performance,
   each group's 1M / 6M / YTD / 1Y move against SPY and SMH, a three-line macro
   backdrop (VIX, yield curve, dollar), and whether Taiwan/China headline volume this
   week is above or below its 3-month average.
2. **Group deep-dive.** Pick a group and a ticker to see a candlestick chart with 50-
   and 200-day moving averages, volume and RSI(14) in separate panels, with policy
   events marked. A table shows every ticker's price, % changes, RSI, distance from
   its moving averages and next earnings date.
3. **My watchlist.** Add or remove any ticker. For each one it shows price, % changes,
   RSI, which link of the chain it belongs to (or "outside the chain"), its 90-day
   correlation with the rest of its group, and its Taiwan exposure score. On
   Streamlit Cloud the watchlist resets when the app restarts.
4. **Drivers.** Charts of the 10-year yield, the 10-year minus 13-week spread, VIX,
   the US Dollar Index and the AI power suppliers, each with a sentence on why it
   matters. A rolling 90-day correlation chart shows how closely each link moves with
   the big buyers.
5. **Chain dynamics.** *Lead-lag:* a heatmap of how a group's return in one week lines
   up with every other group's return the following week, plus a lag-by-lag chart
   (0-4 weeks) for any pair, with a noise band. *Shock simulator:* pick a ticker and a
   one-day move with a slider, and see the move each group would make based on its
   past-year sensitivity (beta) to that ticker, with R-squared to show how reliable it is.
6. **News, Policy & Earnings.** A feed of recent Yahoo Finance headlines, filterable
   by group and scored positive / neutral / negative with VADER, with a 7-day average
   per group. Key policy and geopolitical events from `data/policy_events.csv` are
   drawn on a chart of the groups, and a table shows how each group moved 1, 5 and 20
   trading days after each event. The earnings ripple heatmaps show how every chain
   group moved 1 and 5 days after NVDA, TSM, ASML and MSFT reports over the last 3 years.
7. **Geopolitics.** GDELT headlines for "Taiwan semiconductor", "China export
   controls chips", "chip tariffs", "TSMC" and "rare earths", plus any Yahoo headline
   mentioning Taiwan, China, tariffs, sanctions or export controls. A daily
   headline-count chart sits above TSM, EWT and the USD/TWD rate. The Taiwan exposure
   table shows each group's and ticker's average move on TSM's 5 worst days of the past year.
8. **Backtest.** The sector signal tested on SMH since 2012 against buy-and-hold, plus
   a score of how often its risk-on / risk-off calls got SMH's direction right.
9. **About & glossary.** What the dashboard does, what each page is for, and a
   plain-English explanation of every technical term.

## The signal rule

Each condition below is one vote:

| Vote | Condition |
|---|---|
| (a) | SMH closes above its 50-day moving average |
| (b) | SMH beat SPY over the last 3 months (63 trading days) |
| (c) | The Big buyers group (equal-weighted) is above its 50-day moving average |
| (d) | The 7-day average VADER sentiment of chain headlines is positive |

**3-4 votes = Hot, 2 = Neutral, 0-1 = Cooling.** It describes current conditions and
doesn't forecast anything.

## Backtest method

- **Data:** daily adjusted closes for SMH, SPY and the Big buyers from Yahoo Finance,
  trading from January 2012 to today. Earlier 2011 data warms up the indicators.
- **Signal:** only the price votes (a), (b) and (c), because there is no free history
  of news sentiment.
- **Strategies:**
  - *On/off:* 100% SMH at 2-3 votes, cash at 0-1.
  - *Scaled:* 100% at 3 votes, 50% at 2, 0% at 0-1.
  - *Buy & hold SMH* as the benchmark.
- **No look-ahead:** the votes at day *t*'s close set the position for day *t+1*.
- **Costs:** 0.1% of the amount traded on every position change. Cash earns 0%.
- **Metrics:** CAGR, max drawdown, Sharpe and Sortino (annualized, risk-free rate 0),
  win rate (share of invested days with a positive return), number of trades (days the
  position changed) and % of days invested.
- **Split:** in-sample 2012-2019 and out-of-sample 2020-today. The rule was written
  once and not tuned on either period.

### Results (run on 2026-12-18, saved in `data/backtest_results.csv`)

| Period | Strategy | CAGR % | Max DD % | Sharpe | Sortino | Win rate % | Trades | % invested |
|---|---|---|---|---|---|---|---|---|
| Full 2012-today | On/off | 13.79 | -36.39 | 0.71 | 0.83 | 53.81 | 276 | 70.73 |
| Full 2012-today | Scaled | 11.92 | -27.58 | 0.71 | 0.82 | 53.59 | 571 | 70.73 |
| Full 2012-today | Buy & hold SMH | 27.19 | -45.30 | 0.94 | 1.27 | 54.23 | 0 | 100.00 |
| In-sample 2012-2019 | On/off | 8.84 | -26.53 | 0.61 | 0.71 | 54.66 | 153 | 72.47 |
| In-sample 2012-2019 | Scaled | 6.95 | -21.19 | 0.56 | 0.66 | 54.39 | 313 | 72.47 |
| In-sample 2012-2019 | Buy & hold SMH | 23.15 | -27.02 | 1.08 | 1.51 | 54.77 | 0 | 100.00 |
| Out-of-sample 2020-today | On/off | 19.78 | -36.39 | 0.81 | 0.99 | 52.78 | 123 | 68.74 |
| Out-of-sample 2020-today | Scaled | 17.91 | -27.58 | 0.84 | 1.01 | 52.62 | 258 | 68.74 |
| Out-of-sample 2020-today | Buy & hold SMH | 31.99 | -45.30 | 0.91 | 1.28 | 53.60 | 0 | 100.00 |

**What it says:** in both periods the signal earned much less than simply holding
SMH, with a lower Sharpe ratio. Its only advantage was smaller drawdowns, about -28%
for the scaled version against -45% for buy-and-hold. A trend filter that sits in
cash about 30% of the time misses too many of the sharp rebounds in a sector that rose
about 27% a year. The numbers are reported as they came out, and past results don't
guarantee future performance.

### Direction calls (saved in `data/direction_results.csv`)

The same price votes are read as a three-way call: **risk-on** (3 votes, calls SMH up),
**neutral** (2 votes, no call) and **risk-off** (0-1 votes, calls SMH down). Each call
is made at day *t*'s close and scored on SMH's return over the next day, week (5
trading days) or month (21 trading days). Weekly and monthly calls are taken every 5
or 21 days so the periods don't overlap. Accuracy is compared with an **always-up
baseline** on the same dates, because SMH rose more often than it fell. A model that
only matches that baseline has no skill. The z-score tests whether the gap could be luck.

| Horizon | Period | Calls | Accuracy % | Always-up % | Edge (pts) | z | Risk-on hit % | Risk-off hit % |
|---|---|---|---|---|---|---|---|---|
| Next day | In-sample 2012-19 | 1,546 | 51.36 | 54.66 | -3.30 | -2.61 | 54.68 | 45.39 |
| Next day | Out-of-sample 2020+ | 1,396 | 49.93 | 54.01 | -4.08 | -3.06 | 53.24 | 44.79 |
| Next week | In-sample 2012-19 | 310 | 55.16 | 60.65 | -5.48 | -1.98 | 62.44 | 42.48 |
| Next week | Out-of-sample 2020+ | 284 | 51.06 | 56.69 | -5.63 | -1.92 | 56.47 | 42.98 |
| Next month | In-sample 2012-19 | 68 | 48.53 | 55.88 | -7.35 | -1.22 | 53.66 | 40.74 |
| Next month | Out-of-sample 2020+ | 71 | 53.52 | 63.38 | -9.86 | -1.72 | 63.64 | 37.04 |

**What it says:** the calls were right about 50-55% of the time, which is *below* the
always-up baseline at every horizon. Risk-off calls were right less than half the
time, and SMH actually rose slightly more on average after a risk-off call than after
a risk-on call. In other words, chip stocks tended to bounce back after a sell-off
rather than keep falling. The signal has no skill at calling direction. Its value is
in risk control: the scaled version cut the worst drawdown from -45% to -28%. The rule
was not tuned to improve these numbers.

### Second rule, tested once: 12-month momentum

To check whether *any* simple rule beats the baseline, one more rule was taken from
published research and written down before it was run, in
[`docs/preregistration.md`](docs/preregistration.md) (committed before the test; see
the git history). Rule: **risk-on if SMH is up over the last 252 trading days, else
risk-off.** Success criterion fixed in advance: out-of-sample (2020-today) next-month
accuracy must beat always-up with z > 2.

| Horizon | Period | Calls | Accuracy % | Always-up % | Edge (pts) | z |
|---|---|---|---|---|---|---|
| **Next month** | **Out-of-sample 2020+** | **83** | **61.45** | **63.86** | **-2.41** | **-0.46** |
| Next month | In-sample 2012-19 | 96 | 56.25 | 62.50 | -6.25 | -1.26 |
| Next week | Out-of-sample 2020+ | 349 | 54.15 | 56.45 | -2.29 | -0.86 |
| Next day | Out-of-sample 2020+ | 1,749 | 53.06 | 53.57 | -0.51 | -0.43 |

**Result: it fails.** It was closer to the baseline than the price votes, because it
was risk-on about 85% of the time, which makes it close to "always up". But it never
beat the baseline. Neither rule shows skill at calling SMH's direction, which matches
the finding that a liquid, heavily traded sector is hard to time with public price data.

### What the chain dynamics show (3 years of weekly data)

- **No link reliably leads another by a week.** Only 1 of the 25 lag-1 correlations
  (Memory one week vs Chip designers the next, -0.20) fell outside the +/-0.16 noise band.
  With 25 pairs tested, about one would cross the band by chance alone, so this is not
  evidence of a lead. News reaches the whole chain within the same week.
- **Same-day sensitivity to TSM** (past year): Memory beta 1.32, Equipment makers 1.08,
  Manufacturers 0.98, Chip designers 0.81, AI power 0.52, Big buyers 0.24. A 10% TSM
  drop implies about -13% for memory but only about -2% for the hyperscalers.

## Glossary

Every technical term in the dashboard, in plain English. The same text appears on the app's **About & glossary** page (both come from `src/glossary.py`).

### The supply chain

| Term | Meaning |
|---|---|
| **Equipment makers** | Companies that build the machines used to make chips (ASML, Applied Materials, Lam Research, KLA). |
| **Manufacturers / foundries** | Factories that turn chip designs into physical chips (TSMC, Intel, GlobalFoundries). |
| **Chip designers** | Companies that design chips but mostly pay foundries to make them (NVIDIA, AMD, Broadcom, Qualcomm). |
| **Memory** | Chips that store data next to the processor; AI servers need huge amounts of it (Micron). |
| **Big buyers / hyperscalers** | The giant cloud companies that buy chips by the data center (Microsoft, Google, Amazon, Meta). |
| **AI power suppliers** | Power companies selling electricity to data centers (Vistra, Constellation Energy). |
| **Capex** | Capital expenditure: money a company spends on long-term assets such as data centers. Big tech's capex is what pays for the whole chain. |
| **Export controls** | US rules that limit which chips and chipmaking tools can be sold to certain countries, mainly China. |
| **CHIPS Act** | A 2022 US law giving grants to build chip factories in the US. |

### Market basics

| Term | Meaning |
|---|---|
| **Ticker** | The short code a stock trades under, e.g. NVDA for NVIDIA. |
| **ETF** | Exchange-traded fund: one stock you can buy that holds a basket of companies. |
| **SPY** | An ETF that tracks the S&P 500, used here as "the overall market". |
| **SMH** | An ETF that holds the biggest chip companies, used as "the chip sector". |
| **EWT** | An ETF that holds Taiwanese companies, used as a gauge of Taiwan's market. |
| **Adjusted prices** | Prices corrected for stock splits and dividends so a split doesn't look like a crash. |
| **Trading day** | A day the US stock market is open (about 252 a year). 1M = 21 trading days, 3M = 63, 6M = 126, 1Y = 252. |
| **YTD** | Year to date: the change since the last close of the previous year. |
| **Equal-weighted group** | A group's move is the plain average of its companies' moves, so one giant company doesn't dominate. |
| **Benchmark** | What a group or strategy is compared against (SPY or SMH). |
| **Earnings report** | A company's quarterly results; stocks often jump or drop the next day. |

### Chart and indicator terms

| Term | Meaning |
|---|---|
| **Candlestick chart** | Each bar shows one day's open, high, low and close. Green means it closed higher than it opened, red lower. |
| **Volume** | How many shares traded that day. |
| **Moving average (50-day, 200-day)** | The average closing price over the last 50 or 200 trading days. Price above it is a common sign of an uptrend. |
| **% vs moving average** | How far today's price is above (+) or below (-) its moving average. |
| **RSI(14)** | Relative Strength Index, 0 to 100, from the last 14 days of gains vs losses. Above 70 is often called overbought, below 30 oversold. |
| **Correlation** | How closely two things move together, from -1 (opposite) to +1 (in lockstep). 0 means unrelated. |
| **Rolling 90-day correlation** | Correlation measured over the most recent 90 days, recalculated every day, so you can see it change over time. |
| **Rebased to 100** | Every line starts at 100 so different prices can be compared on one chart. |

### Macro drivers

| Term | Meaning |
|---|---|
| **10-year Treasury yield** | The interest rate on 10-year US government bonds. Higher rates make future profits worth less today, which tends to hurt growth stocks. |
| **13-week T-bill yield** | The interest rate on 3-month US government debt; it tracks the Federal Reserve's policy rate. |
| **Yield spread / inverted curve** | 10-year minus 13-week yield. When it is below zero ("inverted"), a slowdown has often followed. |
| **VIX** | The market's "fear gauge": expected S&P 500 swings over the next month. Below 20 is calm, above 25 stressed. |
| **US Dollar Index** | The dollar's value against other major currencies. A stronger dollar shrinks foreign sales once converted back. |
| **USD/TWD** | How many Taiwan dollars one US dollar buys. A rising number means a weaker Taiwan dollar. |

### News and geopolitics

| Term | Meaning |
|---|---|
| **Sentiment / VADER** | VADER is a free tool that scores a headline's tone from -1 (negative) to +1 (positive). Above +0.05 counts as positive, below -0.05 negative. |
| **GDELT** | A free global news database. When it refuses requests, which is common on cloud servers, the app uses Yahoo's news search instead. |
| **Geopolitical headline** | A headline mentioning Taiwan, China, tariffs, sanctions, export controls or rare earths. |
| **Headline volume** | How many matching articles were published each day. |
| **Taiwan exposure** | A company's average move on TSMC's 5 worst days of the past year. More negative = more tied to Taiwan. |
| **Event reaction** | How a group moved 1, 5 and 20 trading days after an event, measured from the last close before it. |
| **Earnings ripple** | How each part of the chain moved 1 and 5 days after NVIDIA, TSMC, ASML or Microsoft reported, averaged over 3 years. |
| **Rare earths** | Minerals used in electronics; China produces most of them and has restricted exports. |

### Chain dynamics

| Term | Meaning |
|---|---|
| **Lead-lag** | Whether one group's move this week tends to show up in another group next week. |
| **Noise band** | Correlations smaller than about 2 / square-root of the number of weeks are too small to tell apart from random chance. |
| **Beta** | How much a group has moved, on average, for each 1% move in the chosen company. Beta 1.3 means about 1.3% per 1%. |
| **R-squared** | From 0 to 1: how much of a group's daily moves the chosen company explains. Low means the beta is unreliable. |
| **Shock simulator** | Beta times the slider's move: the past year's typical reaction, not a prediction. |

### The signal and the backtest

| Term | Meaning |
|---|---|
| **Sector signal (votes)** | Four yes/no checks: SMH above its 50-day average, SMH beat SPY over 3 months, big tech above its 50-day average, news tone positive. 3-4 = Hot, 2 = Neutral, 0-1 = Cooling. |
| **Backtest** | Running a rule on past data to see how it would have done. |
| **Buy and hold** | Buying SMH once and never selling: the comparison to beat. |
| **On/off strategy** | Fully in SMH at 2-3 votes, all cash at 0-1. |
| **Scaled strategy** | 100% in SMH at 3 votes, 50% at 2, 0% at 0-1. |
| **Look-ahead bias** | Accidentally using information you wouldn't have had yet. Avoided here by trading on yesterday's signal. |
| **Trading cost** | 0.1% charged every time the position changes, to reflect real fees and price slippage. |
| **CAGR** | Compound annual growth rate: the steady yearly return that would give the same end result. |
| **Max drawdown** | The biggest drop from a peak to a later low. -45% means $100 fell to $55 at the worst point. |
| **Sharpe ratio** | Return per unit of total volatility. Higher is better; about 1 is good for a single sector. |
| **Sortino ratio** | Like Sharpe, but only counts downside swings as risk. |
| **Win rate** | Share of invested days that made money. |
| **% time invested** | Share of days the strategy held any SMH. |
| **In-sample / out-of-sample** | 2012-2019 is in-sample; 2020-today is out-of-sample, the fairer test of whether a rule works on data it wasn't built around. |
| **Risk-on / risk-off** | A call that SMH will go up (risk-on) or down (risk-off). Neutral means no call. |
| **Accuracy** | Share of up/down calls that turned out right. |
| **Always-up baseline** | The accuracy you'd get by always calling "up". Chip stocks rose more often than they fell, so a rule must beat this to show any skill. |
| **Edge** | Accuracy minus the always-up baseline. Negative means worse than always guessing up. |
| **z-score** | How unusual the edge is. Beyond +2 or -2 it is unlikely to be luck. |
| **Pre-registration** | Writing a test plan down, and committing it to GitHub, before running it, so the rule can't be tweaked after seeing results. |
| **12-month momentum** | A published rule: call "up" if SMH rose over the past year, otherwise "down". |

## Design decisions

- **Equal-weighted groups.** Each group is the plain average of its tickers' returns,
  so a single giant like NVDA doesn't drown out the rest of its group.
- **Trading-day windows.** 1M = 21, 3M = 63, 6M = 126 and 1Y = 252 trading days. YTD
  is measured from the last close of the previous year.
- **Daily, adjusted bars only** (`auto_adjust=True`), so splits and dividends don't
  create false jumps.
- **One rule, two uses.** `signals.price_votes()` feeds both the live banner and the
  backtest, so the backtest tests exactly the rule shown in the app.
- **Earnings timing.** A report at or after 4pm New York time is first traded the
  next day, so the reaction is measured from that day's close. Pre-market or overnight
  reports (usual for TSM and ASML) are measured from the previous close. The
  reporting company is left out of its own group's average.
- **Event reactions** are measured from the last close before the event date.
- **Taiwan exposure** is the average move on TSM's 5 worst days of the past year. It
  is a simple, transparent measure of how much each link falls together with TSMC.
- **Lead-lag on weekly returns.** Daily cross-day correlations are mostly noise; weekly
  returns over 3 years give about 157 points, and a +/-2/sqrt(n) band flags what is too small to trust.
- **Betas, not predictions.** The shock simulator multiplies a past-year beta by the
  slider. It shows sensitivity, and R-squared is shown next to it so a low-fit beta
  isn't over-read.
- **Accuracy against a baseline.** A direction model is scored against "always up",
  because in a rising sector 55% accuracy can mean no skill at all.
- **US trading days only.** Currencies and futures also trade on some US market
  holidays. Those rows are dropped, because one blank day would leave a 50-day average
  empty for 50 days and add fake "no move" days to the group indexes.
- **Backup news source.** GDELT often refuses shared cloud servers. When it does, the
  Geopolitics feed uses Yahoo's news search for the same topics. Google News RSS was
  ruled out because its terms allow personal use only.
- **Caching.** Prices are cached for 5 minutes, and Yahoo and GDELT news for 30 minutes.
- **Failing gracefully.** A missing ticker, earnings date or headline, or a GDELT
  refusal, shows a warning instead of crashing the app. GDELT allows one request
  every 5 seconds, so requests are spaced 6 seconds apart. If the volume timeline
  fails, the chart counts the headlines in the feed instead.
- **All settings in `src/config.py`:** tickers, keywords, windows, thresholds and costs.

## Project structure

```
app.py                     Streamlit UI and page flow only
src/config.py              ticker groups, keywords and settings
src/data_fetcher.py        all yfinance price/earnings calls and caching
src/indicators.py          moving averages, RSI(14), % changes, rolling correlation
src/charts.py              Plotly charts
src/signals.py             sector signal and macro backdrop
src/chain.py               lead-lag correlations and the shock simulator
src/summary.py             rules-based weekly summary
src/glossary.py            plain-English page guide and glossary
src/news.py                yfinance headlines and VADER sentiment
src/geopolitics.py         GDELT news, geopolitical tagging, Taiwan exposure
src/earnings.py            earnings ripple analysis
src/watchlist.py           watchlist load/save
src/backtest.py            backtest engine and metrics
data/policy_events.csv     hand-editable list of key events
data/watchlist.json        your watchlist
data/backtest_results.csv  saved backtest results
data/direction_results.csv saved direction-call accuracy
```

## About `data/policy_events.csv`

The file holds 20 past events (10 policy and market, 10 geopolitical) in four categories: export controls, CHIPS Act
awards, big tech capex announcements and geopolitical events such as PLA drills around
Taiwan, Chinese mineral export bans and US tariff announcements. **Check every date and
title by hand before relying on them.** They were entered from memory and only some
have source links. To add an event, add a row with `date,title,category,link`, using
one of the categories `geopolitical`, `export_controls`, `chips_act`, `capex` or `market`.

## Limitations

- Yahoo returns only the latest ~10 headlines per ticker, so the 7-day sentiment
  samples are small, and VADER, a general-purpose lexicon, can misread financial language.
- GDELT is free and rate-limited, and it often refuses requests from Streamlit Cloud.
  The feed then falls back to Yahoo's news search, which has no country field, and the
  headline-volume chart counts the feed's headlines instead of GDELT's 3-month timeline.
- Yahoo Finance data is unofficial and can have gaps.
