"""Backtest of the price-based sector signal on SMH, 2012 to today.

Only votes (a), (b) and (c) are used: there is no free history of news sentiment.

Method
  - Votes are computed from each day's close.
  - The position is set from the PREVIOUS day's votes (no look-ahead):
      on/off : 100% SMH at 2-3 votes, cash at 0-1
      scaled : 100% at 3 votes, 50% at 2, 0% at 0-1
  - Each change in position costs 0.1% of the amount traded.
  - Cash earns 0% (a conservative simplification).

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
WARMUP_START = "2011-06-01"  # extra history so the 50-day MA and 3-month return exist on day 1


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


def run(closes=None):
    """Run the full backtest. Returns (results table, daily returns, positions)."""
    if closes is None:
        closes = fetch.fetch_backtest_prices(WARMUP_START)
    buyers = ind.group_index(closes, config.CHAIN_GROUPS[config.BUYERS_GROUP])
    votes = signals.price_votes(closes["SMH"], closes["SPY"], buyers)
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


def save(results):
    results.to_csv(config.BACKTEST_FILE, index=False)


if __name__ == "__main__":
    table, _, _ = run()
    save(table)
    pd.set_option("display.width", 200)
    print(table.drop(columns=["Start", "End"]).to_string(index=False))
    print(f"\nSaved to {config.BACKTEST_FILE}")
