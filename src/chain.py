"""Chain dynamics: which link moves first (lead-lag), and a shock simulator.

Both describe how the links moved together in the past. They are historical
sensitivities, not forecasts.
"""
import numpy as np
import pandas as pd

from src import config
from src import indicators as ind


def weekly_returns(closes, groups):
    """Friday-to-Friday returns of each equal-weighted group index."""
    indexes = pd.DataFrame({g: ind.group_index(closes, t) for g, t in groups.items()})
    return indexes.resample("W-FRI").last().pct_change().dropna()


def lagged_corr(leader, follower, lag):
    """Correlation of the leader's return in week t with the follower's in week t+lag."""
    return leader.corr(follower.shift(-lag))


def lead_lag_table(weekly, lag=1):
    """Rows = leader, columns = follower: correlation at the given lag in weeks."""
    groups = weekly.columns
    table = pd.DataFrame(index=groups, columns=groups, dtype=float)
    for leader in groups:
        for follower in groups:
            table.loc[leader, follower] = lagged_corr(weekly[leader], weekly[follower], lag)
    return table


def lag_profile(weekly, leader, follower, max_lag=4):
    """Correlation at lags 0..max_lag weeks for one pair of groups."""
    lags = range(0, max_lag + 1)
    return pd.Series([lagged_corr(weekly[leader], weekly[follower], k) for k in lags],
                     index=list(lags), name="correlation")


def significance_band(n_weeks):
    """Rough 95% band for a correlation that is really zero: +/- 2 / sqrt(n).

    Correlations inside the band are too small to tell apart from noise.
    """
    return 2 / np.sqrt(n_weeks)


def shock_betas(closes, source, days=252):
    """How much each group has moved per 1% daily move in `source`, over the past year.

    beta = covariance(group, source) / variance(source), from daily returns.
    R-squared says how much of the group's daily moves the source explains (0 to 1).
    """
    src = closes[source].pct_change()
    rows = []
    for group, tickers in config.ALL_GROUPS.items():
        others = [t for t in tickers if t != source]  # leave the source out of its group
        if not others:
            continue
        grp = ind.group_index(closes, others).pct_change()
        both = pd.concat([src, grp], axis=1).dropna().iloc[-days:]
        if len(both) < 60:
            continue
        x, y = both.iloc[:, 0], both.iloc[:, 1]
        beta = x.cov(y) / x.var()
        rows.append({"group": group, "beta": beta, "r_squared": x.corr(y) ** 2})
    return pd.DataFrame(rows)


def simulate_shock(betas, shock_pct):
    """Implied same-day move of each group for a shock of `shock_pct` % in the source."""
    out = betas.copy()
    out["implied move (%)"] = out["beta"] * shock_pct
    return out
