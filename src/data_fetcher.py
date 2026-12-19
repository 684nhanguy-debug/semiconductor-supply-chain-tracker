"""All yfinance price and earnings calls, with caching.

Every function returns something empty (an empty DataFrame, None or []) instead of
raising, so the app can show a warning rather than crash.
"""
import pandas as pd
import streamlit as st
import yfinance as yf

from src import config


def _download(tickers, period=None, start=None):
    """Download daily, adjusted OHLCV bars for a list of tickers.

    Returns a DataFrame with a two-level column index: (field, ticker),
    e.g. ("Close", "NVDA"). Tickers with no data are dropped.
    """
    try:
        data = yf.download(
            list(tickers),
            period=period,
            start=start,
            interval="1d",
            auto_adjust=True,  # prices adjusted for splits and dividends
            progress=False,
            group_by="column",
            threads=True,
        )
    except Exception:
        return pd.DataFrame()
    if data is None or data.empty:
        return pd.DataFrame()
    # A single ticker can come back with flat columns: make it two-level too.
    if not isinstance(data.columns, pd.MultiIndex):
        data.columns = pd.MultiIndex.from_product([data.columns, list(tickers)])
    data.index = pd.to_datetime(data.index).tz_localize(None)
    # Drop tickers whose closes are all missing (delisted or bad symbol).
    closes = data["Close"]
    good = [t for t in closes.columns if closes[t].notna().any()]
    return data.loc[:, data.columns.get_level_values(1).isin(good)]


@st.cache_data(ttl=config.MARKET_TTL, show_spinner="Downloading prices...")
def get_market_data(tickers, period="5y"):
    """OHLCV for many tickers. `tickers` must be a tuple so it can be cached."""
    return _download(tickers, period=period)


def get_closes(tickers, period="5y"):
    """Just the adjusted close prices: one column per ticker."""
    data = get_market_data(tuple(sorted(tickers)), period)
    if data.empty:
        return pd.DataFrame()
    closes = data["Close"].dropna(how="all")
    # Currencies and futures also trade on some US market holidays. Those rows have
    # no stock prices, and a single gap makes a 50-day average blank for 50 days,
    # so keep US trading days only (days when SPY traded).
    if "SPY" in closes.columns:
        closes = closes[closes["SPY"].notna()]
    return closes


def get_ohlcv(ticker, period="5y"):
    """Open/High/Low/Close/Volume for one ticker, taken from the shared download."""
    data = get_market_data(tuple(config.all_tickers()), period)
    if data.empty or ticker not in data["Close"].columns:
        data = get_market_data((ticker,), period)  # ticker outside the main set
    if data.empty or ticker not in data["Close"].columns:
        return pd.DataFrame()
    bars = data.xs(ticker, axis=1, level=1)[["Open", "High", "Low", "Close", "Volume"]]
    return bars.dropna(subset=["Close"])


def missing_tickers(closes, wanted):
    """Tickers we asked for that came back without data."""
    return [t for t in wanted if t not in closes.columns]


@st.cache_data(ttl=config.MARKET_TTL, show_spinner=False)
def get_next_earnings(ticker):
    """Next earnings date, or None if Yahoo has none.

    Tries Ticker.calendar first. Yahoo sometimes blocks that endpoint from cloud
    servers, so it falls back to the earnings-dates table (the first future date).
    """
    try:
        calendar = yf.Ticker(ticker).calendar
        dates = calendar.get("Earnings Date") if isinstance(calendar, dict) else None
        if dates:
            return pd.Timestamp(dates[0]).date()
    except Exception:
        pass
    try:
        table = yf.Ticker(ticker).get_earnings_dates(limit=4)
        future = [ts for ts in table.index if ts >= pd.Timestamp.now(tz=ts.tz)]
        if future:
            return min(future).date()
    except Exception:
        pass
    return None


@st.cache_data(ttl=config.MARKET_TTL, show_spinner=False)
def get_past_earnings(ticker, years=3):
    """Timestamps of reports in the last `years` years (with time of day, US Eastern).

    Only reports that already happened (Reported EPS is filled in) are kept.
    """
    try:
        table = yf.Ticker(ticker).get_earnings_dates(limit=4 * years + 8)
    except Exception:
        return []
    if table is None or table.empty:
        return []
    table = table[table["Reported EPS"].notna()]
    cutoff = pd.Timestamp.now(tz=table.index.tz) - pd.DateOffset(years=years)
    return sorted(ts for ts in table.index if ts >= cutoff)


def fetch_backtest_prices(start):
    """Uncached download for the backtest script (also used by the app)."""
    tickers = ["SMH", "SPY"] + config.CHAIN_GROUPS[config.BUYERS_GROUP]
    data = _download(tickers, start=start)
    return data["Close"] if not data.empty else pd.DataFrame()
