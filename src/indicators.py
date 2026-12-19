"""Moving averages, RSI(14), % changes and rolling correlation, all on daily bars."""
import numpy as np
import pandas as pd

# Lookback windows in trading days (about 21 trading days per month).
PERIOD_DAYS = {"1M": 21, "3M": 63, "6M": 126, "1Y": 252}


def sma(series, window):
    """Simple moving average of the last `window` closes."""
    return series.rolling(window).mean()


def rsi(series, window=14):
    """Relative Strength Index with Wilder's smoothing.

    RSI = 100 - 100 / (1 + average gain / average loss). Above 70 is usually called
    overbought and below 30 oversold.
    """
    change = series.diff()
    gain = change.clip(lower=0)
    loss = -change.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - 100 / (1 + rs)


def pct_change(series, label):
    """% change over a period label: 1M, 3M, 6M, 1Y or YTD."""
    series = series.dropna()
    if series.empty:
        return np.nan
    if label == "YTD":
        last_year = series[series.index.year < series.index[-1].year]
        if last_year.empty:
            return np.nan
        start = last_year.iloc[-1]  # last close of the previous year
    else:
        days = PERIOD_DAYS[label]
        if len(series) <= days:
            return np.nan
        start = series.iloc[-days - 1]
    return (series.iloc[-1] / start - 1) * 100


def pct_from_ma(series, window):
    """How far the last close is above (+) or below (-) its moving average, in %."""
    ma = sma(series, window)
    if ma.dropna().empty:
        return np.nan
    return (series.iloc[-1] / ma.iloc[-1] - 1) * 100


def group_index(closes, tickers):
    """Equal-weighted group index starting at 100.

    Each day the group's return is the plain average of its tickers' daily returns,
    then the returns are compounded. Tickers without data are skipped.
    """
    tickers = [t for t in tickers if t in closes.columns]
    if not tickers:
        return pd.Series(dtype=float)
    prices = closes[tickers].dropna(how="all")  # skip days none of them traded
    daily = prices.pct_change().mean(axis=1, skipna=True)
    daily = daily.iloc[1:].fillna(0)
    return 100 * (1 + daily).cumprod()


def group_pct_change(closes, tickers, label):
    """Equal-weighted average of each ticker's % change over the period."""
    changes = [pct_change(closes[t], label) for t in tickers if t in closes.columns]
    changes = [c for c in changes if not np.isnan(c)]
    return float(np.mean(changes)) if changes else np.nan


def rolling_corr(a, b, window=90):
    """Rolling correlation of two price series' daily returns."""
    returns = pd.concat([a.pct_change(), b.pct_change()], axis=1).dropna()
    return returns.iloc[:, 0].rolling(window).corr(returns.iloc[:, 1])


def last_corr(a, b, window=90):
    """Correlation of daily returns over the last `window` days."""
    corr = rolling_corr(a, b, window).dropna()
    return float(corr.iloc[-1]) if not corr.empty else np.nan
