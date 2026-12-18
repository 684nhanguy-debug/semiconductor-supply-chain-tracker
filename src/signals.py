"""The rules-based sector signal and the macro backdrop.

The signal is a simple vote, not a forecast:
  (a) SMH is above its 50-day moving average
  (b) SMH beat SPY over the last 3 months (63 trading days)
  (c) the Big buyers group is above its 50-day moving average
  (d) 7-day news sentiment for the sector is positive
3-4 votes = Hot, 2 = Neutral, 0-1 = Cooling.
"""
import numpy as np

from src import config
from src import indicators as ind

SIGNAL_RULE = (
    "One vote each for: (a) SMH above its 50-day MA, (b) SMH beat SPY over the last "
    "3 months, (c) Big buyers group above its 50-day MA, (d) 7-day sector news "
    "sentiment is positive. 3-4 votes = Hot, 2 = Neutral, 0-1 = Cooling."
)


def price_votes(smh, spy, buyers):
    """Votes (a), (b) and (c) for every day, as a DataFrame of True/False columns.

    The same function feeds the live banner (last row) and the backtest (all rows),
    so the backtest tests exactly the rule shown in the app.
    """
    n = config.RELATIVE_STRENGTH_DAYS
    votes = (smh.to_frame("smh")
             .join(spy.rename("spy"), how="inner")
             .join(buyers.rename("buyers"), how="inner"))
    votes["a_smh_above_50ma"] = votes["smh"] > ind.sma(votes["smh"], config.MA_SHORT)
    votes["b_smh_beat_spy_3m"] = votes["smh"].pct_change(n) > votes["spy"].pct_change(n)
    votes["c_buyers_above_50ma"] = votes["buyers"] > ind.sma(votes["buyers"], config.MA_SHORT)
    # The first 63 days have no 3-month history: mark them as missing, not False.
    warmup = votes["smh"].pct_change(n).isna() | ind.sma(votes["smh"], config.MA_SHORT).isna()
    cols = ["a_smh_above_50ma", "b_smh_beat_spy_3m", "c_buyers_above_50ma"]
    votes = votes[cols][~warmup]
    return votes


def label_from_votes(n_votes):
    if n_votes >= 3:
        return "Hot"
    if n_votes == 2:
        return "Neutral"
    return "Cooling"


def sector_signal(closes, sentiment_7d):
    """Today's signal. Returns a dict with each vote, the count and the label."""
    buyers = ind.group_index(closes, config.CHAIN_GROUPS[config.BUYERS_GROUP])
    votes = price_votes(closes["SMH"], closes["SPY"], buyers)
    today = votes.iloc[-1]
    result = {
        "(a) SMH above its 50-day MA": bool(today["a_smh_above_50ma"]),
        "(b) SMH beat SPY over 3 months": bool(today["b_smh_beat_spy_3m"]),
        "(c) Big buyers above their 50-day MA": bool(today["c_buyers_above_50ma"]),
        # No headlines means no vote: missing sentiment counts as "not positive".
        "(d) 7-day news sentiment positive": bool(
            sentiment_7d is not None and not np.isnan(sentiment_7d) and sentiment_7d > 0
        ),
    }
    count = sum(result.values())
    return {"votes": result, "count": count, "label": label_from_votes(count)}


def macro_backdrop(closes):
    """Three plain-English lines on VIX, the yield curve and the dollar."""
    lines = []

    if "^VIX" in closes.columns:
        vix = closes["^VIX"].dropna().iloc[-1]
        if vix < config.VIX_CALM:
            mood = "calm"
        elif vix > config.VIX_STRESSED:
            mood = "stressed"
        else:
            mood = "in between"
        lines.append(
            f"**VIX {vix:.1f} ({mood}).** Chip stocks are high-beta, so they tend to "
            "fall harder than the market when fear rises."
        )

    if "^TNX" in closes.columns and "^IRX" in closes.columns:
        spread = (closes["^TNX"] - closes["^IRX"]).dropna().iloc[-1]
        shape = "positive" if spread > 0 else "inverted"
        lines.append(
            f"**10Y minus 13W yield: {spread:+.2f} pts ({shape}).** An inverted curve "
            "has often come before slowdowns, which hit cyclical chip demand."
        )

    if "DX-Y.NYB" in closes.columns:
        dollar = ind.pct_change(closes["DX-Y.NYB"], "1M")
        trend = "rising" if dollar > 0 else "falling"
        lines.append(
            f"**US dollar {dollar:+.1f}% over 1 month ({trend}).** Most chip revenue "
            "is earned abroad, so a stronger dollar shrinks it once converted back."
        )
    return lines
