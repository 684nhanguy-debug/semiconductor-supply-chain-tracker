"""GDELT news fetching, geopolitical tagging and Taiwan exposure math.

Everything here is historical context, not a conflict forecast or a trading signal.
GDELT DOC 2.0 is free and needs no key, but it allows only one request every
5 seconds, so requests are spaced out and a refusal becomes a warning.
"""
import time

import numpy as np
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

from src import config

_last_call = [0.0]  # time of the last GDELT request, shared by all calls


def _gdelt(params):
    """One GDELT request. Returns parsed JSON, or None if GDELT refused or failed."""
    for attempt in range(2):
        wait = 6 - (time.time() - _last_call[0])
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.time()
        try:
            response = requests.get(config.GDELT_URL, params=params, timeout=30,
                                    headers={"User-Agent": "semis-tracker/1.0"})
        except requests.RequestException:
            return None
        if response.status_code == 429:  # rate limited: wait and try once more
            time.sleep(6)
            continue
        if not response.ok:
            return None
        try:
            return response.json()
        except ValueError:  # GDELT answers plain text for bad queries
            return None
    return None


@st.cache_data(ttl=config.NEWS_TTL, show_spinner="Searching GDELT news (takes ~30s)...")
def get_gdelt_articles(days=14):
    """Articles for each keyword search. Returns (DataFrame, list of failed topics)."""
    rows, failed = [], []
    for topic, query in config.GDELT_QUERIES.items():
        data = _gdelt({
            "query": f"{query} sourcelang:english",
            "mode": "artlist",
            "format": "json",
            "maxrecords": 75,
            "timespan": f"{days}d",
            "sort": "datedesc",
        })
        if data is None:
            # GDELT is refusing us: skip the rest instead of waiting on each one.
            failed = [t for t in config.GDELT_QUERIES if t not in {r["topic"] for r in rows}]
            break
        for article in data.get("articles", []):
            rows.append({
                "date": pd.to_datetime(article.get("seendate"), format="%Y%m%dT%H%M%SZ",
                                       utc=True, errors="coerce"),
                "title": article.get("title", ""),
                "source": article.get("domain", ""),
                "country": article.get("sourcecountry", ""),
                "topic": topic,
                "link": article.get("url", ""),
                "feed": "GDELT",
            })
    articles = pd.DataFrame(rows)
    if not articles.empty:
        articles = articles.dropna(subset=["date"]).drop_duplicates(subset=["link"])
        articles = articles.sort_values("date", ascending=False)
    return articles, failed


@st.cache_data(ttl=config.NEWS_TTL, show_spinner="Searching Yahoo news as a backup...")
def get_backup_articles(topics):
    """Yahoo news search for topics GDELT did not answer. `topics` must be a tuple."""
    rows = []
    for topic in topics:
        query, must_have = config.YAHOO_BACKUP_QUERIES[topic]
        try:
            results = yf.Search(query, news_count=20, max_results=1).news or []
        except Exception:
            continue
        for item in results:
            title = item.get("title", "")
            if must_have and not any(w in title.lower() for w in must_have):
                continue
            rows.append({
                "date": pd.to_datetime(item.get("providerPublishTime"), unit="s",
                                       utc=True, errors="coerce"),
                "title": title,
                "source": item.get("publisher", ""),
                "country": "",
                "topic": topic,
                "link": item.get("link", ""),
            })
    articles = pd.DataFrame(rows)
    if not articles.empty:
        articles = articles.dropna(subset=["date"]).drop_duplicates(subset=["link"])
    return articles


@st.cache_data(ttl=config.NEWS_TTL, show_spinner="Fetching GDELT news volume...")
def get_gdelt_volume(months=3):
    """Daily count of articles matching any of the keyword searches.

    Returns a Series indexed by date, or an empty Series if GDELT failed.
    """
    combined = " OR ".join(config.GDELT_QUERIES.values())
    data = _gdelt({
        "query": f"({combined}) sourcelang:english",
        "mode": "timelinevolraw",
        "format": "json",
        "timespan": f"{months}months",
    })
    try:
        points = data["timeline"][0]["data"]
    except (TypeError, KeyError, IndexError):
        return pd.Series(dtype=float)
    dates = pd.to_datetime([p["date"] for p in points], format="%Y%m%dT%H%M%SZ")
    return pd.Series([p["value"] for p in points], index=dates, name="articles")


def volume_vs_average(volume):
    """This week's average daily headline count vs the 3-month daily average."""
    if volume.empty or len(volume) < 14:
        return None
    this_week = volume.iloc[-7:].mean()
    average = volume.mean()
    return {"this_week": this_week, "average": average,
            "ratio": this_week / average if average else np.nan}


def geo_feed(gdelt_articles, yf_news):
    """GDELT articles plus yfinance headlines tagged geopolitical, newest first."""
    parts = []
    if not gdelt_articles.empty:
        parts.append(gdelt_articles)
    if not yf_news.empty:
        y = yf_news[yf_news["geopolitical"]].copy()
        y["country"] = ""
        y["topic"] = "Yahoo headline (" + y["ticker"] + ")"
        y["feed"] = "yfinance"
        parts.append(y[["date", "title", "source", "country", "topic", "link", "feed"]])
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts).sort_values("date", ascending=False).reset_index(drop=True)


def worst_tsm_days(closes, n=5, days=252):
    """Dates of TSM's n worst daily returns in the past year."""
    returns = closes["TSM"].pct_change().dropna().iloc[-days:]
    return returns.nsmallest(n).index


def taiwan_exposure(closes, tickers):
    """Average % move of each ticker on TSM's 5 worst days of the past year.

    A more negative number means the ticker tends to fall with TSM, i.e. it is
    more tied to Taiwan. Returns a Series: ticker -> average move in %.
    """
    if "TSM" not in closes.columns:
        return pd.Series(dtype=float)
    dates = worst_tsm_days(closes)
    returns = closes.pct_change()
    scores = {}
    for t in tickers:
        if t in returns.columns:
            scores[t] = returns.loc[dates, t].mean() * 100
    return pd.Series(scores, name="avg move on TSM's 5 worst days (%)")


def taiwan_exposure_by_group(closes):
    """Group average of the ticker exposure scores, for every chain group."""
    rows = []
    for group, tickers in config.ALL_GROUPS.items():
        scores = taiwan_exposure(closes, tickers)
        rows.append({"group": group, "avg move (%)": scores.mean(),
                     "tickers": ", ".join(tickers)})
    return pd.DataFrame(rows)
