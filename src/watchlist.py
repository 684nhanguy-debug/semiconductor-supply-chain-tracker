"""Load and save the watchlist (a JSON list of tickers).

On Streamlit Community Cloud the file system is temporary, so changes are lost
whenever the app restarts.
"""
import json
from pathlib import Path

from src import config

DEFAULT = ["NVDA"]


def load():
    path = Path(config.WATCHLIST_FILE)
    try:
        tickers = json.loads(path.read_text())
        return [str(t).upper() for t in tickers]
    except (OSError, ValueError):  # no file yet, or a broken one
        return list(DEFAULT)


def save(tickers):
    path = Path(config.WATCHLIST_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(set(tickers)), indent=2))


def add(ticker):
    tickers = load()
    ticker = ticker.strip().upper()
    if ticker and ticker not in tickers:
        tickers.append(ticker)
        save(tickers)
    return tickers


def remove(ticker):
    tickers = [t for t in load() if t != ticker]
    save(tickers)
    return tickers
