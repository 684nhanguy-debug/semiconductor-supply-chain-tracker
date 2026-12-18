"""Backtest of the price-based sector signal on SMH, 2012 to today.

Only votes (a), (b) and (c) are used: there is no free history of news sentiment.

Method
  - Votes are computed from each day's close.
  - The position is set from the PREVIOUS day's votes (no look-ahead):
      on/off : 100% SMH at 2-3 votes, cash at 0-1
      scaled : 100% at 3 votes, 50% at 2, 0% at 0-1
  - Each change in position costs 0.1% of the amount traded.
  - Cash earns 0% (a conservative simplification).

The same votes are also scored as direction calls (see direction_test):
  3 votes = risk-on (calls SMH up), 2 = neutral (no call), 0-1 = risk-off (calls down)

Run it on its own with:  python -m src.backtest
Past results do not guarantee future performance.
"""
import numpy as np
import pandas as pd

from src import config
from src import data_fetcher as fetch
from src import indicators as ind
from src import signals

TRADING_DAYS = 252
WARMUP_START = "2010-12-01"  # extra history so the 12-month return exists on day 1


def positions(votes):
    """Target position (0 to 1) for each strategy, from the vote count."""
    count = votes.sum(axis=1)
    on_off = (count >= 2).astype(float)
    scaled = count.map({3: 1.0, 2: 0.5}).fillna(0.0)
    return pd.DataFrame({"On/off": on_off, "Scaled": scaled})


def strategy_returns(smh, votes):
    """Daily returns of both strategies and buy-and-hold, plus the positions held."""
    target = positions(votes)
    held = target.shift(1)  # yesterday's signal is traded today: no look-ahead
    smh_ret = smh.pct_change().reindex(held.index)
    returns = pd.DataFrame(index=held.index)
    for name in target.columns:
        cost = held[name].diff().abs() * config.TRADING_COST
        returns[name] = held[name] * smh_ret - cost.fillna(0)
    returns["Buy & hold SMH"] = smh_ret
    held["Buy & hold SMH"] = 1.0
    start = pd.Timestamp(config.BACKTEST_START)
    return returns[returns.index >= start].dropna(), held[held.index >= start]


def max_drawdown(daily):
    equity = (1 + daily).cumprod()
    return (equity / equity.cummax() - 1).min()


def metrics(daily, held):
    """Performance numbers for one return stream (risk-free rate taken as 0)."""
    years = len(daily) / TRADING_DAYS
    total = (1 + daily).prod()
    downside = daily[daily < 0].std()
    invested = held > 0
    return {
        "CAGR %": (total ** (1 / years) - 1) * 100,
        "Max drawdown %": max_drawdown(daily) * 100,
        "Sharpe": daily.mean() / daily.std() * np.sqrt(TRADING_DAYS),
        "Sortino": daily.mean() / downside * np.sqrt(TRADING_DAYS),
        # Share of invested days that made money.
        "Win rate %": (daily[invested] > 0).mean() * 100 if invested.any() else np.nan,
        "Trades": int((held.diff().abs() > 0).sum()),
        "% time invested": invested.mean() * 100,
    }


def compute_votes(closes):
    buyers = ind.group_index(closes, config.CHAIN_GROUPS[config.BUYERS_GROUP])
    return signals.price_votes(closes["SMH"], closes["SPY"], buyers)


def run(closes=None):
    """Run the full backtest. Returns (results table, daily returns, positions)."""
    if closes is None:
        closes = fetch.fetch_backtest_prices(WARMUP_START)
    votes = compute_votes(closes)
    returns, held = strategy_returns(closes["SMH"], votes)
    held = held.loc[returns.index]

    periods = {
        "Full (2012-today)": returns.index >= pd.Timestamp(config.BACKTEST_START),
        "In-sample (2012-2019)": returns.index <= pd.Timestamp(config.IN_SAMPLE_END),
        "Out-of-sample (2020-today)": returns.index > pd.Timestamp(config.IN_SAMPLE_END),
    }
    rows = []
    for period, mask in periods.items():
        for strategy in returns.columns:
            dates = returns.index[mask]
            row = {"Period": period, "Strategy": strategy}
            row.update(metrics(returns.loc[mask, strategy], held.loc[mask, strategy]))
            row.update({"Start": dates[0].date(), "End": dates[-1].date()})
            rows.append(row)
    return pd.DataFrame(rows).round(2), returns, held


# ---------- direction calls ---------------------------------------------------

HORIZONS = {"Next day": 1, "Next week": 5, "Next month": 21}


def calls(votes):
    """+1 = risk-on (calls SMH up), -1 = risk-off (calls down), 0 = neutral (no call)."""
    count = votes.sum(axis=1)
    return count.map({3: 1, 2: 0}).fillna(-1).astype(int)


def momentum_calls(smh, lookback=252):
    """Pre-registered second rule (docs/preregistration.md): 12-month time-series momentum.

    +1 (risk-on) if SMH is up over the last 252 trading days, else -1 (risk-off).
    """
    past = smh / smh.shift(lookback) - 1
    return np.where(past > 0, 1, -1)[past.notna().values], past.dropna().index


def score_calls(call, forward):
    """Score directional calls against what SMH actually did next.

    `forward` is SMH's return over the following horizon. Neutral calls are skipped.
    The baseline is "always call up" on the same dates: a model is only useful if it
    beats that, because chip stocks rose more often than they fell.
    """
    both = pd.concat([call.rename("call"), forward.rename("fwd")], axis=1).dropna()
    both = both[both["call"] != 0]
    n = len(both)
    if n == 0:
        return {}
    up = both["fwd"] > 0
    correct = (both["call"] == 1) == up
    accuracy = correct.mean()
    baseline = up.mean()
    # z-score of accuracy vs the baseline (normal approximation to a binomial test)
    z = (accuracy - baseline) / np.sqrt(baseline * (1 - baseline) / n)
    on, off = both["call"] == 1, both["call"] == -1
    return {
        "Calls": n,
        "Accuracy %": accuracy * 100,
        "Always-up baseline %": baseline * 100,
        "Edge (pts)": (accuracy - baseline) * 100,
        "z-score": z,
        "Risk-on calls": int(on.sum()),
        "Risk-on hit %": up[on].mean() * 100 if on.any() else np.nan,
        "Risk-off calls": int(off.sum()),
        "Risk-off hit %": (~up[off]).mean() * 100 if off.any() else np.nan,
        "Avg SMH after risk-on %": both.loc[on, "fwd"].mean() * 100,
        "Avg SMH after risk-off %": both.loc[off, "fwd"].mean() * 100,
    }


def direction_test(closes=None, rule="Price votes"):
    """Accuracy of the risk-on / neutral / risk-off calls, in and out of sample.

    Calls are made at day t's close and scored on SMH's return from t to t+h.
    For h > 1, calls are sampled every h days so that periods don't overlap
    (overlapping periods would count the same move several times).
    """
    if closes is None:
        closes = fetch.fetch_backtest_prices(WARMUP_START)
    if rule == "12-month momentum":
        values, index = momentum_calls(closes["SMH"].dropna())
        call = pd.Series(values, index=index)
    else:
        call = calls(compute_votes(closes))
    call = call[call.index >= pd.Timestamp(config.BACKTEST_START)]
    smh = closes["SMH"]
    split = pd.Timestamp(config.IN_SAMPLE_END)
    rows = []
    for name, h in HORIZONS.items():
        forward = (smh.shift(-h) / smh - 1).reindex(call.index)
        sampled = call.iloc[::h]
        for period, mask in [("In-sample (2012-2019)", sampled.index <= split),
                             ("Out-of-sample (2020-today)", sampled.index > split),
                             ("Full (2012-today)", sampled.index == sampled.index)]:
            row = {"Rule": rule, "Horizon": name, "Period": period}
            row.update(score_calls(sampled[mask], forward))
            rows.append(row)
    return pd.DataFrame(rows).round(2)


def save(results, direction=None):
    results.to_csv(config.BACKTEST_FILE, index=False)
    if direction is not None:
        direction.to_csv(config.DIRECTION_FILE, index=False)


if __name__ == "__main__":
    prices = fetch.fetch_backtest_prices(WARMUP_START)
    table, _, _ = run(prices)
    direction = pd.concat([direction_test(prices),
                           direction_test(prices, "12-month momentum")])
    save(table, direction)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(table.drop(columns=["Start", "End"]).to_string(index=False))
    print()
    print(direction.to_string(index=False))
    print(f"\nSaved to {config.BACKTEST_FILE} and {config.DIRECTION_FILE}")
