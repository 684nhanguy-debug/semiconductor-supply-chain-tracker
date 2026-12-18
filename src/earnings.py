"""Earnings ripple: when one link of the chain reports, how do the others move?

Historical averages only, not a forecast of the next report.
"""
import numpy as np
import pandas as pd

from src import config
from src import data_fetcher as fetch
from src import indicators as ind


def base_day(index, report_time):
    """The last close *before* the market could react to the report.

    Reports at or after 4pm New York time are first traded the next day, so the
    base is that day's close. Earlier reports (pre-market or overnight, as TSM and
    ASML usually do) are traded the same day, so the base is the previous close.
    """
    day = pd.Timestamp(report_time.date())
    if report_time.hour >= 16:
        earlier = index[index <= day]
    else:
        earlier = index[index < day]
    return earlier[-1] if len(earlier) else None


def move_after(series, base, days):
    """% move of a series from the base day's close to `days` trading days later."""
    series = series.dropna()
    if base not in series.index:
        return np.nan
    pos = series.index.get_loc(base)
    if pos + days >= len(series):
        return np.nan  # not enough days since the report yet
    return (series.iloc[pos + days] / series.iloc[pos] - 1) * 100


def ripple_table(closes, days):
    """Rows = reporting company, columns = chain group, values = average % move.

    The reporting company is left out of its own group's index, so NVDA's row
    shows how the *other* designers moved.
    """
    table, counts = {}, {}
    for reporter in config.RIPPLE_REPORTERS:
        reports = fetch.get_past_earnings(reporter, config.RIPPLE_YEARS)
        if not reports:
            continue
        row = {}
        for group, tickers in config.CHAIN_GROUPS.items():
            others = [t for t in tickers if t != reporter]
            index = ind.group_index(closes, others)
            if index.empty:
                continue
            moves = [move_after(index, base_day(index.index, r), days) for r in reports]
            row[group] = np.nanmean(moves) if not all(np.isnan(moves)) else np.nan
        table[reporter] = row
        counts[reporter] = len(reports)
    return pd.DataFrame(table).T, counts
