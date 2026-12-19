"""Plain-English explanations of every technical term used in the dashboard.

One source for both the app's "About & glossary" page and the README, so the two
always say the same thing.
"""

ABOUT = (
    "This dashboard follows the AI chip industry as one connected supply chain. "
    "Companies that build chipmaking machines sell to the factories that make the "
    "chips; the factories make chips for the companies that design them; memory "
    "makers supply the same servers; and big tech companies buy all of it for their "
    "data centers. When one link has a shock, such as a bad earnings report, a new "
    "export rule or tension around Taiwan, the dashboard shows how far it travels "
    "down the chain. It uses free data only (Yahoo Finance and GDELT) and is an "
    "analysis tool, not investment advice."
)

PAGES = [
    ("Overview", "A weekly summary, the sector signal (Hot / Neutral / Cooling), the "
                 "chain colored by last month's move, each group against the market, "
                 "the macro backdrop, and how much Taiwan/China news there is."),
    ("Group deep-dive", "Pick a part of the chain and a company to see its price chart "
                        "with trend lines and a table of every company in that group."),
    ("My watchlist", "Add any stock and see how it is doing, which part of the chain "
                     "it belongs to, and how exposed it is to Taiwan."),
    ("Drivers", "Interest rates, market fear, the US dollar and power producers: the "
                "outside forces that move all chip stocks at once."),
    ("Chain dynamics", "Does one part of the chain move first? And a simulator: if one "
                       "company drops X% in a day, how far does the rest fall?"),
    ("News, Policy & Earnings", "Headlines scored for tone, key policy events marked on "
                                "the charts, and how each part of the chain reacts when "
                                "NVIDIA, TSMC, ASML or Microsoft report earnings."),
    ("Geopolitics", "Taiwan/China news, Taiwan's market and currency, and which parts "
                    "of the chain fall hardest on TSMC's worst days."),
    ("Backtest", "A test of the sector signal on 14 years of data, and how often its "
                 "up/down calls were right compared with always guessing \"up\"."),
]

# (section, [(term, plain-English meaning), ...])
GLOSSARY = [
    ("The supply chain", [
        ("Equipment makers", "Companies that build the machines used to make chips "
                             "(ASML, Applied Materials, Lam Research, KLA)."),
        ("Manufacturers / foundries", "Factories that turn chip designs into physical "
                                      "chips (TSMC, Intel, GlobalFoundries)."),
        ("Chip designers", "Companies that design chips but mostly pay foundries to make "
                           "them (NVIDIA, AMD, Broadcom, Qualcomm)."),
        ("Memory", "Chips that store data next to the processor; AI servers need huge "
                   "amounts of it (Micron)."),
        ("Big buyers / hyperscalers", "The giant cloud companies that buy chips by the "
                                      "data center (Microsoft, Google, Amazon, Meta)."),
        ("AI power suppliers", "Power companies selling electricity to data centers "
                               "(Vistra, Constellation Energy)."),
        ("Capex", "Capital expenditure: money a company spends on long-term assets such "
                  "as data centers. Big tech's capex is what pays for the whole chain."),
        ("Export controls", "US rules that limit which chips and chipmaking tools can be "
                            "sold to certain countries, mainly China."),
        ("CHIPS Act", "A 2022 US law giving grants to build chip factories in the US."),
    ]),
    ("Market basics", [
        ("Ticker", "The short code a stock trades under, e.g. NVDA for NVIDIA."),
        ("ETF", "Exchange-traded fund: one stock you can buy that holds a basket of "
                "companies."),
        ("SPY", "An ETF that tracks the S&P 500, used here as \"the overall market\"."),
        ("SMH", "An ETF that holds the biggest chip companies, used as \"the chip "
                "sector\"."),
        ("EWT", "An ETF that holds Taiwanese companies, used as a gauge of Taiwan's "
                "market."),
        ("Adjusted prices", "Prices corrected for stock splits and dividends so a split "
                            "doesn't look like a crash."),
        ("Trading day", "A day the US stock market is open (about 252 a year). 1M = 21 "
                        "trading days, 3M = 63, 6M = 126, 1Y = 252."),
        ("YTD", "Year to date: the change since the last close of the previous year."),
        ("Equal-weighted group", "A group's move is the plain average of its companies' "
                                 "moves, so one giant company doesn't dominate."),
        ("Benchmark", "What a group or strategy is compared against (SPY or SMH)."),
        ("Earnings report", "A company's quarterly results; stocks often jump or drop "
                            "the next day."),
    ]),
    ("Chart and indicator terms", [
        ("Candlestick chart", "Each bar shows one day's open, high, low and close. Green "
                              "means it closed higher than it opened, red lower."),
        ("Volume", "How many shares traded that day."),
        ("Moving average (50-day, 200-day)", "The average closing price over the last 50 "
                                             "or 200 trading days. Price above it is a "
                                             "common sign of an uptrend."),
        ("% vs moving average", "How far today's price is above (+) or below (-) its "
                                "moving average."),
        ("RSI(14)", "Relative Strength Index, 0 to 100, from the last 14 days of gains "
                    "vs losses. Above 70 is often called overbought, below 30 oversold."),
        ("Correlation", "How closely two things move together, from -1 (opposite) to "
                        "+1 (in lockstep). 0 means unrelated."),
        ("Rolling 90-day correlation", "Correlation measured over the most recent 90 "
                                       "days, recalculated every day, so you can see it "
                                       "change over time."),
        ("Rebased to 100", "Every line starts at 100 so different prices can be compared "
                           "on one chart."),
    ]),
    ("Macro drivers", [
        ("10-year Treasury yield", "The interest rate on 10-year US government bonds. "
                                   "Higher rates make future profits worth less today, "
                                   "which tends to hurt growth stocks."),
        ("13-week T-bill yield", "The interest rate on 3-month US government debt; it "
                                 "tracks the Federal Reserve's policy rate."),
        ("Yield spread / inverted curve", "10-year minus 13-week yield. When it is below "
                                          "zero (\"inverted\"), a slowdown has often "
                                          "followed."),
        ("VIX", "The market's \"fear gauge\": expected S&P 500 swings over the next "
                "month. Below 20 is calm, above 25 stressed."),
        ("US Dollar Index", "The dollar's value against other major currencies. A "
                            "stronger dollar shrinks foreign sales once converted back."),
        ("USD/TWD", "How many Taiwan dollars one US dollar buys. A rising number means "
                    "a weaker Taiwan dollar."),
    ]),
    ("News and geopolitics", [
        ("Sentiment / VADER", "VADER is a free tool that scores a headline's tone from -1 "
                              "(negative) to +1 (positive). Above +0.05 counts as "
                              "positive, below -0.05 negative."),
        ("GDELT", "A free global news database. When it refuses requests, which is "
                  "common on cloud servers, the app uses Yahoo's news search instead."),
        ("Geopolitical headline", "A headline mentioning Taiwan, China, tariffs, "
                                  "sanctions, export controls or rare earths."),
        ("Headline volume", "How many matching articles were published each day."),
        ("Taiwan exposure", "A company's average move on TSMC's 5 worst days of the past "
                            "year. More negative = more tied to Taiwan."),
        ("Event reaction", "How a group moved 1, 5 and 20 trading days after an event, "
                           "measured from the last close before it."),
        ("Earnings ripple", "How each part of the chain moved 1 and 5 days after NVIDIA, "
                            "TSMC, ASML or Microsoft reported, averaged over 3 years."),
        ("Rare earths", "Minerals used in electronics; China produces most of them and "
                        "has restricted exports."),
    ]),
    ("Chain dynamics", [
        ("Lead-lag", "Whether one group's move this week tends to show up in another "
                     "group next week."),
        ("Noise band", "Correlations smaller than about 2 / square-root of the number of "
                       "weeks are too small to tell apart from random chance."),
        ("Beta", "How much a group has moved, on average, for each 1% move in the "
                 "chosen company. Beta 1.3 means about 1.3% per 1%."),
        ("R-squared", "From 0 to 1: how much of a group's daily moves the chosen company "
                      "explains. Low means the beta is unreliable."),
        ("Shock simulator", "Beta times the slider's move: the past year's typical "
                            "reaction, not a prediction."),
    ]),
    ("The signal and the backtest", [
        ("Sector signal (votes)", "Four yes/no checks: SMH above its 50-day average, SMH "
                                  "beat SPY over 3 months, big tech above its 50-day "
                                  "average, news tone positive. 3-4 = Hot, 2 = Neutral, "
                                  "0-1 = Cooling."),
        ("Backtest", "Running a rule on past data to see how it would have done."),
        ("Buy and hold", "Buying SMH once and never selling: the comparison to beat."),
        ("On/off strategy", "Fully in SMH at 2-3 votes, all cash at 0-1."),
        ("Scaled strategy", "100% in SMH at 3 votes, 50% at 2, 0% at 0-1."),
        ("Look-ahead bias", "Accidentally using information you wouldn't have had yet. "
                            "Avoided here by trading on yesterday's signal."),
        ("Trading cost", "0.1% charged every time the position changes, to reflect real "
                         "fees and price slippage."),
        ("CAGR", "Compound annual growth rate: the steady yearly return that would give "
                 "the same end result."),
        ("Max drawdown", "The biggest drop from a peak to a later low. -45% means $100 "
                         "fell to $55 at the worst point."),
        ("Sharpe ratio", "Return per unit of total volatility. Higher is better; about 1 "
                         "is good for a single sector."),
        ("Sortino ratio", "Like Sharpe, but only counts downside swings as risk."),
        ("Win rate", "Share of invested days that made money."),
        ("% time invested", "Share of days the strategy held any SMH."),
        ("In-sample / out-of-sample", "2012-2019 is in-sample; 2020-today is "
                                      "out-of-sample, the fairer test of whether a rule "
                                      "works on data it wasn't built around."),
        ("Risk-on / risk-off", "A call that SMH will go up (risk-on) or down (risk-off). "
                               "Neutral means no call."),
        ("Accuracy", "Share of up/down calls that turned out right."),
        ("Always-up baseline", "The accuracy you'd get by always calling \"up\". Chip "
                               "stocks rose more often than they fell, so a rule must "
                               "beat this to show any skill."),
        ("Edge", "Accuracy minus the always-up baseline. Negative means worse than always "
                 "guessing up."),
        ("z-score", "How unusual the edge is. Beyond +2 or -2 it is unlikely to be luck."),
        ("Pre-registration", "Writing a test plan down, and committing it to GitHub, "
                             "before running it, so the rule can't be tweaked after "
                             "seeing results."),
        ("12-month momentum", "A published rule: call \"up\" if SMH rose over the past "
                              "year, otherwise \"down\"."),
    ]),
]


def readme_markdown():
    """The glossary as Markdown tables, for pasting into the README."""
    lines = []
    for section, terms in GLOSSARY:
        lines += [f"### {section}", "", "| Term | Meaning |", "|---|---|"]
        lines += [f"| **{term}** | {meaning} |" for term, meaning in terms]
        lines.append("")
    return "\n".join(lines)
