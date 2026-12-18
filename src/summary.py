"""A plain-English weekly summary, written from the data with simple rules (no AI).

Each sentence is built from a number shown elsewhere in the app, so every claim in
the summary can be checked on the page it comes from.
"""
import numpy as np

from src import config
from src import indicators as ind


def _leader_and_laggard(closes, label):
    perf = {g: ind.group_pct_change(closes, t, label) for g, t in config.CHAIN_GROUPS.items()}
    perf = {g: v for g, v in perf.items() if not np.isnan(v)}
    if not perf:
        return None
    best = max(perf, key=perf.get)
    worst = min(perf, key=perf.get)
    return best, perf[best], worst, perf[worst]


def _weekly_change(series):
    series = series.dropna()
    return (series.iloc[-1] / series.iloc[-6] - 1) * 100 if len(series) > 6 else np.nan


def weekly_summary(closes, signal, geo_volume=None):
    """Return a list of short sentences describing the chain this week."""
    sentences = []

    chain = _leader_and_laggard(closes, "1M")
    if chain:
        best, best_v, worst, worst_v = chain
        sentences.append(f"Over the past month **{best}** led the chain ({best_v:+.1f}%) "
                         f"and **{worst}** lagged ({worst_v:+.1f}%).")

    # Biggest single-ticker move over the last 5 trading days
    tickers = [t for g in config.ALL_GROUPS.values() for t in g if t in closes.columns]
    week = {t: _weekly_change(closes[t]) for t in tickers}
    week = {t: v for t, v in week.items() if not np.isnan(v)}
    if week:
        mover = max(week, key=lambda t: abs(week[t]))
        sentences.append(f"The biggest move this week was **{mover}** ({week[mover]:+.1f}%, "
                         f"{config.group_of(mover)}).")

    if "SMH" in closes.columns and "SPY" in closes.columns:
        gap = _weekly_change(closes["SMH"]) - _weekly_change(closes["SPY"])
        verb = "beat" if gap > 0 else "trailed"
        sentences.append(f"Chips (SMH) {verb} the S&P 500 by {abs(gap):.1f} pts this week.")

    sentences.append(f"The sector signal reads **{signal['label']}** "
                     f"({signal['count']}/4 votes).")

    if "^VIX" in closes.columns:
        vix = closes["^VIX"].dropna().iloc[-1]
        mood = ("calm" if vix < config.VIX_CALM
                else "stressed" if vix > config.VIX_STRESSED else "elevated but not stressed")
        sentences.append(f"Market fear is {mood} (VIX {vix:.1f}).")

    if geo_volume:
        direction = "above" if geo_volume["this_week"] > geo_volume["average"] else "below"
        sentences.append(f"Taiwan/China chip headlines are running {direction} their "
                         f"3-month average ({(geo_volume['ratio'] - 1) * 100:+.0f}%).")
    return sentences
