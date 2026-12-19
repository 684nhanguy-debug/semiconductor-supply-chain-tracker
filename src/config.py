"""All ticker groups, keywords and settings in one place.

Edit this file to change what the dashboard tracks. Everything else reads from here.
"""
from pathlib import Path

# --- Supply chain groups, ordered left to right along the chain --------------
# Equipment makers build the machines -> foundries make the chips -> designers
# design them -> memory feeds them -> hyperscalers buy them by the data center.
CHAIN_GROUPS = {
    "Equipment makers": ["ASML", "AMAT", "LRCX", "KLAC"],
    "Manufacturers": ["TSM", "INTC", "GFS"],
    "Chip designers": ["NVDA", "AMD", "AVGO", "QCOM"],
    "Memory": ["MU"],
    "Big buyers": ["MSFT", "GOOGL", "AMZN", "META"],
}

# Groups that sit next to the chain rather than inside it.
SIDE_GROUPS = {
    "AI power suppliers": ["VST", "CEG"],
}

# Every group you can pick on the deep-dive page.
ALL_GROUPS = {**CHAIN_GROUPS, **SIDE_GROUPS}

BENCHMARKS = ["SPY", "SMH"]

# Macro drivers: name -> Yahoo symbol
DRIVERS = {
    "10Y yield": "^TNX",
    "13W T-bill yield": "^IRX",
    "VIX": "^VIX",
    "US Dollar Index": "DX-Y.NYB",
}

# Taiwan indicators
TAIWAN = {
    "Taiwan ETF (EWT)": "EWT",
    "USD/TWD": "TWD=X",
}

BUYERS_GROUP = "Big buyers"


def all_tickers():
    """Every symbol the app needs prices for, without duplicates."""
    symbols = []
    for tickers in ALL_GROUPS.values():
        symbols += tickers
    symbols += BENCHMARKS + list(DRIVERS.values()) + list(TAIWAN.values())
    return sorted(set(symbols))


def group_of(ticker):
    """Return the supply chain group a ticker belongs to, or None."""
    for group, tickers in ALL_GROUPS.items():
        if ticker in tickers:
            return group
    return None


# --- Signal settings ---------------------------------------------------------
MA_SHORT = 50
MA_LONG = 200
RSI_WINDOW = 14
CORR_WINDOW = 90
RELATIVE_STRENGTH_DAYS = 63  # about 3 months of trading days
SENTIMENT_DAYS = 7

# Macro thresholds
VIX_CALM = 20
VIX_STRESSED = 25

# --- Backtest settings -------------------------------------------------------
BACKTEST_START = "2012-01-01"
IN_SAMPLE_END = "2019-12-31"
TRADING_COST = 0.001  # 0.1% per trade, charged on the size of each position change

# --- Caching (seconds) -------------------------------------------------------
MARKET_TTL = 5 * 60
NEWS_TTL = 30 * 60

# --- Earnings ripple ---------------------------------------------------------
RIPPLE_REPORTERS = ["NVDA", "TSM", "ASML", "MSFT"]
RIPPLE_YEARS = 3

# --- Geopolitics -------------------------------------------------------------
GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
# topic label -> GDELT search phrase
GDELT_QUERIES = {
    "Taiwan semiconductor": '"Taiwan semiconductor"',
    "China export controls": '"China export controls" chips',
    "Chip tariffs": '"chip tariffs"',
    "TSMC": "TSMC",
    "Rare earths": '"rare earths"',
}
# Backup when GDELT refuses (it often blocks cloud servers): Yahoo's news search.
# topic -> (search words, words a title must contain, or None to keep every result)
YAHOO_BACKUP_QUERIES = {
    "Taiwan semiconductor": ("Taiwan semiconductor", None),
    "China export controls": ("export controls", None),
    "Chip tariffs": ("tariffs", ["chip", "semiconductor", "tsmc", "nvidia", "taiwan"]),
    "TSMC": ("TSMC", None),
    "Rare earths": ("rare earths", None),
}
# A yfinance headline containing any of these words is tagged "geopolitical".
GEO_KEYWORDS = [
    "taiwan", "china", "chinese", "beijing", "tariff", "sanction",
    "export control", "export curb", "export ban", "rare earth",
]

# --- Files -------------------------------------------------------------------
# Paths are built from this file's location so the app works from any folder.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WATCHLIST_FILE = DATA_DIR / "watchlist.json"
EVENTS_FILE = DATA_DIR / "policy_events.csv"
BACKTEST_FILE = DATA_DIR / "backtest_results.csv"
DIRECTION_FILE = DATA_DIR / "direction_results.csv"
