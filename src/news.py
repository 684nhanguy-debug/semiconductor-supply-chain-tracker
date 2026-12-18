"""yfinance headline fetching and VADER sentiment scoring.

Headlines and sentiment are historical context, not trading signals.
"""
import pandas as pd
import streamlit as st
import yfinance as yf
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from src import config

_analyzer = SentimentIntensityAnalyzer()


def tone(score):
    """VADER's usual cut-offs: above +0.05 positive, below -0.05 negative."""
    if score > 0.05:
        return "positive"
    if score < -0.05:
        return "negative"
    return "neutral"


def is_geopolitical(text):
    text = text.lower()
    return any(word in text for word in config.GEO_KEYWORDS)


def _parse(item, ticker):
    """Turn one raw yfinance news item into a flat dict (or None if unusable)."""
    content = item.get("content", item)  # newer yfinance nests fields under "content"
    title = content.get("title")
    if not title:
        return None
    date = content.get("pubDate") or content.get("providerPublishTime")
    provider = content.get("provider") or {}
    url = (content.get("canonicalUrl") or {}).get("url") or content.get("link", "")
    return {
        "date": pd.to_datetime(date, utc=True, errors="coerce"),
        "ticker": ticker,
        "title": title,
        "source": provider.get("displayName", "") if isinstance(provider, dict) else "",
        "link": url,
    }


@st.cache_data(ttl=config.NEWS_TTL, show_spinner="Fetching headlines...")
def get_headlines(tickers):
    """Recent headlines for every ticker, scored with VADER.

    Returns (DataFrame, list of tickers that failed). `tickers` must be a tuple.
    """
    rows, failed = [], []
    for ticker in tickers:
        try:
            items = yf.Ticker(ticker).news or []
        except Exception:
            failed.append(ticker)
            continue
        for item in items:
            row = _parse(item, ticker)
            if row:
                rows.append(row)
    if not rows:
        return pd.DataFrame(), failed

    news = pd.DataFrame(rows).dropna(subset=["date"])
    news["group"] = news["ticker"].map(config.group_of)
    news["sentiment"] = news["title"].map(lambda t: _analyzer.polarity_scores(t)["compound"])
    news["tone"] = news["sentiment"].map(tone)
    news["geopolitical"] = news["title"].map(is_geopolitical)
    # The same story is often listed under several tickers: keep one copy per ticker.
    news = news.drop_duplicates(subset=["ticker", "title"])
    return news.sort_values("date", ascending=False).reset_index(drop=True), failed


def recent(news, days=config.SENTIMENT_DAYS):
    if news.empty:
        return news
    cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)
    return news[news["date"] >= cutoff]


def sentiment_by_group(news):
    """Average 7-day VADER score per group (one headline counted once per group)."""
    last_week = recent(news).drop_duplicates(subset=["group", "title"])
    if last_week.empty:
        return pd.DataFrame(columns=["group", "avg sentiment", "headlines"])
    table = last_week.groupby("group")["sentiment"].agg(["mean", "count"]).reset_index()
    table.columns = ["group", "avg sentiment", "headlines"]
    return table


def sector_sentiment(news):
    """Average 7-day score across all chain headlines (each story counted once)."""
    in_chain = recent(news)
    in_chain = in_chain[in_chain["group"].isin(config.CHAIN_GROUPS)]
    in_chain = in_chain.drop_duplicates(subset=["title"])
    return float(in_chain["sentiment"].mean()) if not in_chain.empty else float("nan")


def chain_tickers():
    tickers = []
    for group_tickers in config.ALL_GROUPS.values():
        tickers += group_tickers
    return tuple(tickers)
