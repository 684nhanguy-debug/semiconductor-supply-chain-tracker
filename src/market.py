"""Stock data from yfinance (free, no key): live prices, and how stocks moved after past events.

Historical moves are examples of what happened, not predictions.
"""
import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=300, show_spinner=False)
def live_prices(tickers):
    """Last close and 1-day % change for each ticker. `tickers` must be a tuple."""
    tickers = [t for t in tickers if t]
    if not tickers:
        return pd.DataFrame()
    try:
        raw = yf.download(tickers, period="10d", interval="1d", auto_adjust=True,
                          progress=False, group_by="column", threads=True)
    except Exception:
        return pd.DataFrame()
    if raw is None or raw.empty:
        return pd.DataFrame()
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].set_axis(tickers, axis=1)
    rows = []
    for t in tickers:
        if t not in close.columns:
            continue
        s = close[t].dropna()
        if len(s) < 2:
            continue
        rows.append({"ticker": t, "price": float(s.iloc[-1]),
                     "change_1d_pct": float((s.iloc[-1] / s.iloc[-2] - 1) * 100),
                     "as_of": s.index[-1].date()})
    return pd.DataFrame(rows)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def event_moves(date, tickers):
    """% move of each ticker 1 and 5 trading days after an event, from the last close before it."""
    start = pd.Timestamp(date) - pd.Timedelta(days=10)
    end = pd.Timestamp(date) + pd.Timedelta(days=14)
    rows = []
    for t in tickers:
        try:
            s = yf.download(t, start=start, end=end, interval="1d", auto_adjust=True,
                            progress=False)["Close"]
            s = s.iloc[:, 0] if isinstance(s, pd.DataFrame) else s
            s = s.dropna()
            s.index = pd.to_datetime(s.index).tz_localize(None)
        except Exception:
            continue
        before = s[s.index < pd.Timestamp(date)]
        after = s[s.index >= pd.Timestamp(date)]
        if before.empty or len(after) < 5:
            continue
        base = before.iloc[-1]
        rows.append({"ticker": t,
                     "move_1d_pct": float((after.iloc[0] / base - 1) * 100),
                     "move_5d_pct": float((after.iloc[4] / base - 1) * 100)})
    return pd.DataFrame(rows)
