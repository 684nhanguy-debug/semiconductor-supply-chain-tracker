"""Semiconductor Supply Chain Tracker: Streamlit UI and page flow only.

All the data work lives in src/. Run with:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

from src import backtest, charts, config
from src import data_fetcher as fetch
from src import chain, earnings, geopolitics, glossary, news, signals, summary
from src import indicators as ind
from src import watchlist

st.set_page_config(page_title="Semiconductor Supply Chain Tracker", layout="wide")

DISCLAIMER = (
    "Analysis tool only, not investment advice. News, sentiment, event reactions and "
    "geopolitical data are historical context, not trading signals or conflict forecasts."
)


# ---------- shared data -------------------------------------------------------

def load_closes():
    closes = fetch.get_closes(config.all_tickers())
    if closes.empty:
        st.error("Could not download any prices from Yahoo Finance. Try again in a minute.")
        st.stop()
    missing = fetch.missing_tickers(closes, config.all_tickers())
    if missing:
        st.warning(f"No price data for: {', '.join(missing)}. They are left out.")
    return closes


def load_events():
    try:
        events = pd.read_csv(config.EVENTS_FILE, parse_dates=["date"])
        return events.sort_values("date")
    except (OSError, ValueError, KeyError):
        st.warning(f"Could not read {config.EVENTS_FILE}; event markers are hidden.")
        return pd.DataFrame(columns=["date", "title", "category", "link"])


def load_news():
    headlines, failed = news.get_headlines(news.chain_tickers())
    if failed:
        st.warning(f"No headlines for: {', '.join(failed)}.")
    if headlines.empty:
        st.warning("No yfinance headlines came back, so sentiment is unavailable.")
    return headlines


def group_indexes(closes, groups):
    """Equal-weighted index for each group, as one DataFrame."""
    return pd.DataFrame({g: ind.group_index(closes, t) for g, t in groups.items()})


def fmt_pct(value):
    return "n/a" if value is None or pd.isna(value) else f"{value:+.1f}%"


# ---------- pages -------------------------------------------------------------

def page_overview(closes, headlines):
    st.header("Overview: which link of the chain is leading?")

    # Sector signal banner
    sentiment = news.sector_sentiment(headlines)
    signal = signals.sector_signal(closes, sentiment)
    banner = {"Hot": st.success, "Neutral": st.info, "Cooling": st.error}[signal["label"]]
    banner(f"### Semiconductor sector: **{signal['label']}** ({signal['count']}/4 votes)")
    volume = geopolitics.get_gdelt_volume()
    geo = geopolitics.volume_vs_average(volume)

    st.markdown("#### This week in the chain")
    for sentence in summary.weekly_summary(closes, signal, geo):
        st.markdown(f"- {sentence}")
    st.caption("Written automatically from the numbers on these pages, using fixed rules.")

    cols = st.columns(4)
    for col, (name, passed) in zip(cols, signal["votes"].items()):
        col.markdown(f"{'✅' if passed else '❌'} {name}")
    st.caption(f"Rule: {signals.SIGNAL_RULE} 7-day chain sentiment: "
               f"{'n/a' if np.isnan(sentiment) else f'{sentiment:+.2f}'} (VADER, -1 to +1). "
               "The rule describes current conditions; it is not a forecast.")

    # Supply chain strip
    st.subheader("The chain, left to right (1-month move)")
    perf_1m = {g: ind.group_pct_change(closes, t, "1M") for g, t in config.CHAIN_GROUPS.items()}
    st.plotly_chart(charts.chain_strip(perf_1m), width="stretch")
    st.caption("Equipment makers sell to foundries, foundries make chips for designers, "
               "memory goes into the same servers, and hyperscalers buy it all. "
               "Green = up over the last month, red = down.")

    # Performance vs benchmarks
    st.subheader("Each group vs SPY and SMH")
    periods = ["1M", "6M", "YTD", "1Y"]
    rows = {g: [ind.group_pct_change(closes, t, p) for p in periods]
            for g, t in config.ALL_GROUPS.items()}
    for bench in config.BENCHMARKS:
        if bench in closes.columns:
            rows[bench] = [ind.pct_change(closes[bench], p) for p in periods]
    table = pd.DataFrame(rows, index=periods).T
    st.plotly_chart(charts.performance_bars(table), width="stretch")
    st.dataframe(table.style.format("{:+.1f}%", na_rep="n/a"), width="stretch")
    st.caption("Groups are equal-weighted: the plain average of each ticker's % change.")

    # Macro backdrop
    st.subheader("Macro backdrop")
    for line in signals.macro_backdrop(closes):
        st.markdown(f"- {line}")

    # Geopolitical news volume
    st.subheader("Geopolitical news volume (Taiwan / China / chips)")
    if geo is None:
        st.warning("GDELT did not answer, so headline volume is unavailable right now. "
                   "It allows one request every 5 seconds and often refuses shared cloud "
                   "servers; reload later.")
    else:
        above = geo["this_week"] > geo["average"]
        st.metric("Articles per day, last 7 days",
                  f"{geo['this_week']:,.0f}",
                  f"{(geo['ratio'] - 1) * 100:+.0f}% vs 3-month average",
                  delta_color="inverse")
        st.caption(f"Headline volume this week is **{'above' if above else 'below'}** its "
                   "3-month average. More coverage is context, not a forecast of conflict.")


def page_deep_dive(closes, events):
    st.header("Group deep-dive")
    group = st.selectbox("Group", list(config.ALL_GROUPS))
    tickers = [t for t in config.ALL_GROUPS[group] if t in closes.columns]
    if not tickers:
        st.warning("No data for any ticker in this group.")
        return
    ticker = st.selectbox("Ticker", tickers)

    bars = fetch.get_ohlcv(ticker)
    if bars.empty:
        st.warning(f"No daily bars for {ticker}.")
    else:
        st.plotly_chart(charts.candlestick(bars, ticker, events), width="stretch")
        st.caption("Dotted vertical lines are events from data/policy_events.csv "
                   "(orange = geopolitical, purple = export controls, green = CHIPS Act, "
                   "pink = capex, grey = market).")

    rows = []
    for t in tickers:
        s = closes[t].dropna()
        next_date = fetch.get_next_earnings(t)
        rows.append({
            "Ticker": t, "Price": s.iloc[-1],
            "1M": ind.pct_change(s, "1M"), "6M": ind.pct_change(s, "6M"),
            "YTD": ind.pct_change(s, "YTD"), "1Y": ind.pct_change(s, "1Y"),
            "RSI(14)": ind.rsi(s).iloc[-1],
            "vs 50-day MA": ind.pct_from_ma(s, config.MA_SHORT),
            "vs 200-day MA": ind.pct_from_ma(s, config.MA_LONG),
            "Next earnings": str(next_date) if next_date else "n/a",
        })
    table = pd.DataFrame(rows).set_index("Ticker")
    pct_cols = ["1M", "6M", "YTD", "1Y", "vs 50-day MA", "vs 200-day MA"]
    st.dataframe(table.style.format({**{c: "{:+.1f}%" for c in pct_cols},
                                     "Price": "${:,.2f}", "RSI(14)": "{:.0f}"},
                                    na_rep="n/a"), width="stretch")


def page_watchlist(closes):
    st.header("My watchlist")
    st.info("On Streamlit Community Cloud the watchlist resets to the default whenever "
            "the app restarts, because the server's disk is temporary.")

    col1, col2 = st.columns(2)
    new = col1.text_input("Add a ticker (e.g. SNPS)")
    if col1.button("Add") and new:
        watchlist.add(new)
        st.rerun()
    current = watchlist.load()
    if current:
        drop = col2.selectbox("Remove a ticker", current)
        if col2.button("Remove"):
            watchlist.remove(drop)
            st.rerun()
    if not current:
        st.write("Your watchlist is empty.")
        return

    extra = [t for t in current if t not in closes.columns]
    all_closes = closes
    if extra:
        extra_closes = fetch.get_closes(extra)
        if not extra_closes.empty:
            all_closes = closes.join(extra_closes, how="left")
    exposure = geopolitics.taiwan_exposure(all_closes, current)

    rows = []
    for t in current:
        if t not in all_closes.columns:
            st.warning(f"No price data for {t}. Check the symbol.")
            continue
        s = all_closes[t].dropna()
        group = config.group_of(t)
        corr = np.nan
        if group:
            peers = [p for p in config.ALL_GROUPS[group] if p != t]
            if peers:
                corr = ind.last_corr(s, ind.group_index(all_closes, peers), config.CORR_WINDOW)
        rows.append({
            "Ticker": t, "Price": s.iloc[-1],
            "1M": ind.pct_change(s, "1M"), "6M": ind.pct_change(s, "6M"),
            "YTD": ind.pct_change(s, "YTD"), "RSI(14)": ind.rsi(s).iloc[-1],
            "Chain group": group or "outside the chain",
            "90d corr with group": corr,
            "Taiwan exposure": exposure.get(t, np.nan),
        })
    if rows:
        table = pd.DataFrame(rows).set_index("Ticker")
        st.dataframe(table.style.format({"Price": "${:,.2f}", "1M": "{:+.1f}%",
                                         "6M": "{:+.1f}%", "YTD": "{:+.1f}%",
                                         "RSI(14)": "{:.0f}", "90d corr with group": "{:.2f}",
                                         "Taiwan exposure": "{:+.2f}%"}, na_rep="n/a"),
                     width="stretch")
        st.caption("Correlation is with the rest of the ticker's group (itself left out), "
                   "so single-ticker groups like Memory show n/a. Taiwan exposure = average "
                   "move on TSM's 5 worst days of the past year (see Geopolitics).")


def page_drivers(closes):
    st.header("Drivers: what moves the whole chain")
    recent = closes.iloc[-504:]  # about two years

    def show(symbol, title, y, why, hline=None):
        if symbol in recent.columns:
            st.plotly_chart(charts.line(recent[symbol].dropna(), title, y, hline=hline),
                            width="stretch")
            st.caption(why)
        else:
            st.warning(f"No data for {title}.")

    col1, col2 = st.columns(2)
    with col1:
        show("^TNX", "10-year Treasury yield", "%",
             "Higher long-term yields make far-off profits worth less today, which "
             "tends to weigh on richly valued growth stocks like chip designers.")
        show("^VIX", "VIX (expected S&P 500 volatility)", "index",
             "Chip stocks usually fall more than the market when fear spikes.",
             hline=config.VIX_STRESSED)
        power = ind.group_index(recent, config.SIDE_GROUPS["AI power suppliers"])
        if not power.empty:
            st.plotly_chart(charts.line(power, "AI power suppliers (VST, CEG), index",
                                        "index = 100"), width="stretch")
            st.caption("Data centers need huge amounts of electricity; power producers "
                       "trade partly on how fast AI build-outs are expected to grow.")
    with col2:
        if "^TNX" in recent.columns and "^IRX" in recent.columns:
            spread = (recent["^TNX"] - recent["^IRX"]).dropna()
            st.plotly_chart(charts.line(spread, "Yield spread: 10Y minus 13W", "pts",
                                        hline=0), width="stretch")
            st.caption("Below zero (inverted) has often come before slowdowns, and chip "
                       "demand is one of the most cyclical parts of tech.")
        show("DX-Y.NYB", "US Dollar Index", "index",
             "Most chip sales happen outside the US, so a strong dollar trims "
             "reported revenue and makes US chips pricier abroad.")

    st.subheader("How closely does each part of the chain follow big tech spending?")
    buyers = ind.group_index(closes, config.CHAIN_GROUPS[config.BUYERS_GROUP])
    others = {g: t for g, t in config.ALL_GROUPS.items() if g != config.BUYERS_GROUP}
    corr = pd.DataFrame({g: ind.rolling_corr(ind.group_index(closes, t), buyers,
                                             config.CORR_WINDOW) for g, t in others.items()})
    st.plotly_chart(charts.multi_line(corr.iloc[-504:].dropna(how="all"),
                                      "Rolling 90-day correlation with the Big buyers group",
                                      "correlation", hline=0), width="stretch")
    st.caption("1 = moves in lockstep with the hyperscalers, 0 = unrelated. A rising line "
               "means that link is trading more on big tech's AI spending.")


def page_chain_dynamics(closes):
    st.header("Chain dynamics: does one link move first?")
    st.caption("Historical relationships only, not forecasts.")

    # Lead-lag
    st.subheader("Lead-lag: does last week's move in one link show up in another?")
    weekly = chain.weekly_returns(closes.iloc[-3 * 252:], config.CHAIN_GROUPS)
    band = chain.significance_band(len(weekly))
    st.plotly_chart(charts.heatmap(chain.lead_lag_table(weekly, lag=1),
                                   "Correlation of the row's return in week t with the "
                                   "column's return in week t+1", unit="", height=400),
                    width="stretch")
    st.caption(f"Based on {len(weekly)} weeks over the last 3 years. Values inside "
               f"+/-{band:.2f} are too small to tell apart from noise. With 25 pairs, "
               "one or two crossing that band by chance alone is expected. Near-zero values "
               "mean the market prices news into the whole chain within the same week.")

    col1, col2 = st.columns(2)
    groups = list(config.CHAIN_GROUPS)
    leader = col1.selectbox("Leader", groups, index=groups.index(config.BUYERS_GROUP))
    follower = col2.selectbox("Follower", groups, index=0)
    profile = chain.lag_profile(weekly, leader, follower)
    st.plotly_chart(charts.lag_bars(profile, band, f"{leader} (week t) vs "
                                                   f"{follower} (week t + lag)"),
                    width="stretch")
    st.caption("Lag 0 = same week. A colored bar beyond the dashed lines is a "
               "relationship bigger than noise; grey bars are not.")

    # Shock simulator
    st.subheader("Shock simulator: if one link drops, how far does it ripple?")
    tickers = [t for g in config.CHAIN_GROUPS.values() for t in g if t in closes.columns]
    col1, col2 = st.columns(2)
    source = col1.selectbox("Shocked ticker", tickers, index=tickers.index("TSM")
                            if "TSM" in tickers else 0)
    shock = col2.slider("Size of the one-day move (%)", -20, 20, -10)
    betas = chain.shock_betas(closes, source)
    if betas.empty:
        st.warning("Not enough history to estimate sensitivities.")
        return
    result = chain.simulate_shock(betas, shock)
    st.plotly_chart(charts.shock_bars(result, source, shock), width="stretch")
    st.dataframe(result.set_index("group").style.format(
        {"beta": "{:.2f}", "r_squared": "{:.2f}", "implied move (%)": "{:+.1f}%"}),
        width="stretch")
    st.caption("Beta = how much each group moved per 1% move in the shocked ticker, from "
               "the past year of daily returns (the ticker itself is left out of its group). "
               "R-squared (0 to 1) says how reliable that is: low values mean the group "
               "often goes its own way. Real shocks can be bigger than any day in the sample.")


def page_news(closes, headlines, events):
    st.header("News, Policy & Earnings")
    st.caption(DISCLAIMER)

    # Headline feed
    st.subheader("Recent headlines")
    if not headlines.empty:
        choice = st.selectbox("Filter by group", ["All"] + list(config.ALL_GROUPS))
        feed = headlines if choice == "All" else headlines[headlines["group"] == choice]
        show = feed[["date", "ticker", "source", "title", "tone", "sentiment", "link"]].copy()
        show["date"] = show["date"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(show, width="stretch", hide_index=True,
                     column_config={"link": st.column_config.LinkColumn("link")})

        st.subheader("7-day average sentiment by group")
        by_group = news.sentiment_by_group(headlines)
        st.dataframe(by_group.style.format({"avg sentiment": "{:+.2f}"}),
                     hide_index=True, width="stretch")
        st.caption("VADER scores each headline from -1 (negative) to +1 (positive); "
                   "above +0.05 counts as positive, below -0.05 as negative. Yahoo only "
                   "returns the latest ~10 headlines per ticker, so samples are small.")

    # Policy events
    st.subheader("Key policy and geopolitical events")
    if events.empty:
        return
    st.dataframe(events.assign(date=events["date"].dt.date), hide_index=True,
                 width="stretch",
                 column_config={"link": st.column_config.LinkColumn("link")})
    indexes = group_indexes(closes, config.ALL_GROUPS)
    st.plotly_chart(charts.multi_line(indexes,
                                      "Chain groups (rebased to 100) with events marked",
                                      "index", events=events), width="stretch")

    st.markdown("**How each group moved after each event** (from the last close before it)")
    tabs = st.tabs(["1 trading day", "5 trading days", "20 trading days"])
    for tab, days in zip(tabs, [1, 5, 20]):
        rows = []
        for _, e in events.iterrows():
            row = {"date": e["date"].date(), "event": e["title"]}
            for g in indexes.columns:
                s = indexes[g].dropna()
                before = s.index[s.index < e["date"]]
                row[g] = earnings.move_after(s, before[-1], days) if len(before) else np.nan
            rows.append(row)
        table = pd.DataFrame(rows)
        groups = list(indexes.columns)
        tab.dataframe(table.style.format({g: "{:+.1f}%" for g in groups}, na_rep="n/a")
                      .map(charts.events_table_style, subset=groups),
                      hide_index=True, width="stretch")

    # Earnings ripple
    st.subheader("When one link reports, how does the rest of the chain react?")
    st.caption("Average move of each chain group after each company's reports over the "
               "past 3 years. The reporting company is left out of its own group.")
    for days in (1, 5):
        table, counts = earnings.ripple_table(closes, days)
        if table.empty:
            st.warning("No earnings dates came back from Yahoo Finance.")
            break
        table.index = [f"{r} ({counts[r]} reports)" for r in table.index]
        st.plotly_chart(charts.heatmap(table, f"Average move over the next {days} "
                                              f"trading day{'s' if days > 1 else ''}"),
                        width="stretch")
    missing = [r for r in config.RIPPLE_REPORTERS if not fetch.get_past_earnings(r)]
    if missing:
        st.warning(f"No earnings dates for: {', '.join(missing)}.")


def page_geopolitics(closes, headlines):
    st.header("Geopolitics: how tied is the chain to Taiwan?")
    st.caption("Historical context only: not a conflict forecast or a trading signal.")

    articles, failed = geopolitics.get_gdelt_articles()
    if failed:
        backup = geopolitics.get_backup_articles(tuple(failed))
        st.info(f"GDELT did not answer for: {', '.join(failed)} (it often rate-limits "
                f"shared cloud servers). Using Yahoo's news search for those topics "
                f"instead ({len(backup)} headlines; country is not available there).")
        if not backup.empty:
            backup["feed"] = "Yahoo search"
            articles = pd.concat([articles, backup]) if not articles.empty else backup
    feed = geopolitics.geo_feed(articles, headlines)

    st.subheader("Geopolitical news volume vs Taiwan prices")
    volume = geopolitics.get_gdelt_volume()
    if volume.empty and not feed.empty:
        st.info("GDELT volume unavailable, so this counts the headlines in the feed below.")
        volume = feed.set_index("date").resample("D").size().rename("articles")
        volume.index = volume.index.tz_localize(None)
    if not volume.empty:
        start = volume.index[0]
        prices = closes[[c for c in ["TSM", "EWT", "TWD=X"] if c in closes.columns]]
        st.plotly_chart(charts.volume_vs_prices(volume, prices[prices.index >= start]),
                        width="stretch")
        st.caption("A higher USD/TWD means a weaker Taiwan dollar, which often happens "
                   "when money leaves Taiwan during tense periods.")

    st.subheader("Taiwan exposure")
    if "TSM" in closes.columns:
        worst = geopolitics.worst_tsm_days(closes)
        tsm_moves = closes["TSM"].pct_change().loc[worst] * 100
        st.caption("TSM's 5 worst days of the past year: " + ", ".join(
            f"{d.date()} ({m:+.1f}%)" for d, m in tsm_moves.items()))
        col1, col2 = st.columns(2)
        col1.markdown("**By group**")
        col1.dataframe(geopolitics.taiwan_exposure_by_group(closes)
                       .style.format({"avg move (%)": "{:+.2f}%"}),
                       hide_index=True, width="stretch")
        tickers = [t for g in config.ALL_GROUPS.values() for t in g if t != "TSM"]
        scores = geopolitics.taiwan_exposure(closes, tickers).sort_values()
        col2.markdown("**By ticker** (most tied to Taiwan first)")
        col2.dataframe(scores.to_frame().style.format("{:+.2f}%"), width="stretch")
        st.caption("Average % move on TSM's worst days. The more negative, the more that "
                   "link has fallen together with Taiwan's chipmaker.")
    else:
        st.warning("No TSM data, so exposure cannot be computed.")

    st.subheader("Feed: keyword searches + geopolitical yfinance headlines")
    if feed.empty:
        st.warning("No geopolitical headlines right now.")
    else:
        topic = st.selectbox("Topic", ["All"] + sorted(feed["topic"].unique()))
        shown = feed if topic == "All" else feed[feed["topic"] == topic]
        shown = shown.assign(date=shown["date"].dt.strftime("%Y-%m-%d %H:%M"))
        st.dataframe(shown[["date", "feed", "source", "country", "topic", "title", "link"]],
                     hide_index=True, width="stretch",
                     column_config={"link": st.column_config.LinkColumn("link")})


@st.cache_data(ttl=config.MARKET_TTL, show_spinner="Running backtest since 2012...")
def run_backtest():
    return backtest.run()


@st.cache_data(ttl=config.MARKET_TTL, show_spinner="Scoring direction calls...")
def run_direction():
    return pd.concat([backtest.direction_test(),
                      backtest.direction_test(rule="12-month momentum")])


def page_backtest():
    st.header("Backtest: would the sector signal have helped?")
    st.markdown(
        "Tests the price-based votes **(a), (b) and (c)** on SMH from 2012 to today with "
        "daily data. Vote (d), news sentiment, is left out because there is no free "
        "history of it.\n\n"
        "- **On/off:** 100% SMH at 2-3 votes, cash at 0-1.\n"
        "- **Scaled:** 100% at 3 votes, 50% at 2, 0% at 0-1.\n"
        "- Yesterday's signal sets today's position (no look-ahead). Each position "
        "change costs 0.1% of the amount traded. Cash earns 0%.\n"
        "- Sharpe and Sortino use a 0% risk-free rate. Win rate = share of invested "
        "days with a positive return. A trade = any day the position changes."
    )
    try:
        results, returns, _ = run_backtest()
    except Exception as error:  # e.g. Yahoo down
        st.error(f"Backtest could not run: {error}")
        return
    for period in results["Period"].unique():
        st.markdown(f"**{period}**")
        part = results[results["Period"] == period].drop(columns=["Period", "Start", "End"])
        st.dataframe(part.set_index("Strategy"), width="stretch")

    st.subheader("Direction calls: how often was the signal right?")
    st.markdown(
        "The same votes as **risk-on** (3 votes, calls SMH up), **neutral** (2, no call) "
        "and **risk-off** (0-1, calls SMH down), scored on what SMH did next. Monthly and "
        "weekly calls are sampled so periods don't overlap. The key column is **Edge**: "
        "accuracy minus the accuracy of always calling \"up\" on the same dates. Chip "
        "stocks rose on more days than they fell, so ~55% accuracy is the bar to beat, "
        "not a result on its own."
    )
    direction = run_direction()
    st.dataframe(direction, hide_index=True, width="stretch")
    st.caption("z-score below -2 or above +2 = the edge is unlikely to be luck. "
               "The rule was not tuned to improve these numbers.")
    st.markdown(
        "**Second rule, 12-month momentum** (risk-on if SMH is up over the last 252 "
        "trading days, else risk-off). It was taken from published research and "
        "written down in `docs/preregistration.md` before it was run, with one test "
        "fixed in advance: out-of-sample next-month accuracy must beat always-up "
        "with z > 2. **Result: 61.45% accuracy vs a 63.86% always-up baseline "
        "(edge -2.4 pts, z = -0.46), so it fails.** Neither rule shows skill at "
        "calling SMH's direction."
    )
    try:
        backtest.save(results, direction)
    except OSError:
        pass

    equity, drawdown = charts.equity_and_drawdown(returns)
    st.plotly_chart(equity, width="stretch")
    st.plotly_chart(drawdown, width="stretch")
    st.warning("Past backtest results do not guarantee future performance. The rule "
               "was not optimized, and the in-sample/out-of-sample split shows how it "
               "held up on data from after 2019.")


def page_about():
    st.header("About & glossary")
    st.markdown(glossary.ABOUT)

    st.subheader("What each page does")
    for name, text in glossary.PAGES:
        st.markdown(f"- **{name}:** {text}")

    st.subheader("Glossary")
    st.caption("Every technical term used in the dashboard, in plain English.")
    for section, terms in glossary.GLOSSARY:
        with st.expander(section, expanded=False):
            for term, meaning in terms:
                st.markdown(f"**{term}**: {meaning}")

    st.subheader("Links")
    st.markdown("- Source code and full method: "
                "[GitHub repository](https://github.com/684nhanguy-debug/"
                "semiconductor-supply-chain-tracker)")
    st.caption(DISCLAIMER + " Past backtest results don't guarantee future performance.")


# ---------- page flow ---------------------------------------------------------

PAGES = ["Overview", "Group deep-dive", "My watchlist", "Drivers", "Chain dynamics",
         "News, Policy & Earnings", "Geopolitics", "Backtest", "About & glossary"]

st.sidebar.title("Semiconductor Supply Chain Tracker")
page = st.sidebar.radio("Page", PAGES)
st.sidebar.caption(DISCLAIMER)
st.sidebar.caption("New here? Open **About & glossary** for what every page and term means.")
st.sidebar.caption("Data: Yahoo Finance (yfinance) and GDELT. Prices cached 5 min, "
                   "news 30 min.")

st.title("Semiconductor Supply Chain Tracker")
st.caption("Equipment → Manufacturers → Designers → Memory → Big buyers. "
           "How a move in one link ripples through the rest.")

if page == "Backtest":
    page_backtest()
elif page == "About & glossary":
    page_about()
else:
    closes = load_closes()
    events = load_events()
    if page == "Overview":
        page_overview(closes, load_news())
    elif page == "Group deep-dive":
        page_deep_dive(closes, events)
    elif page == "My watchlist":
        page_watchlist(closes)
    elif page == "Drivers":
        page_drivers(closes)
    elif page == "Chain dynamics":
        page_chain_dynamics(closes)
    elif page == "News, Policy & Earnings":
        page_news(closes, load_news(), events)
    elif page == "Geopolitics":
        page_geopolitics(closes, load_news())
