"""Load every data file into plain Python/pandas objects.

All numbers live in data/ so they can be edited without touching code.
"""
import json
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Stage columns, left to right in supply order (see Methodology for why packaging
# sits before chip designers: designers can't ship a GPU until it is packaged).
COLUMNS = {
    0: "Design tools & IP",
    1: "Materials",
    2: "Equipment",
    3: "Foundries & memory",
    4: "Packaging & test",
    5: "Chip designers",
    6: "Servers & networking",
    7: "Data centers",
}


def _json(name):
    return json.loads((DATA_DIR / name).read_text())


def load_all():
    """Return one dict holding every data file."""
    companies = pd.read_csv(DATA_DIR / "companies.csv").set_index("id")
    companies["ai_chip_share"] = companies["ai_chip_share"].fillna(0.0)
    companies["ticker"] = companies["ticker"].fillna("")

    edges = pd.read_csv(DATA_DIR / "edges.csv")
    backups = pd.read_csv(DATA_DIR / "backups.csv").set_index("company")
    shares = pd.read_csv(DATA_DIR / "market_share.csv")
    events = pd.read_csv(DATA_DIR / "historical_events.csv")

    return {
        "companies": companies,
        "edges": edges,
        "backups": backups,
        "shares": shares,
        "events": events,
        "assumptions": _json("assumptions.json"),
        "scenarios": _json("scenarios.json")["presets"],
        "keywords": _json("keywords.json"),
        "recommendations": _json("recommendations.json")["fixes"],
        "products": _json("products.json"),
    }


def check_data(data):
    """Return a list of problems in the data files (empty list = all good)."""
    problems = []
    ids = set(data["companies"].index)
    for _, e in data["edges"].iterrows():
        for side in ("supplier", "customer"):
            if e[side] not in ids:
                problems.append(f"edges.csv: unknown company '{e[side]}'")
        if not 0 <= e["weight"] <= 1:
            problems.append(f"edges.csv: weight {e['weight']} out of 0-1 ({e['supplier']}->{e['customer']})")
    for c in data["backups"].index:
        if c not in ids:
            problems.append(f"backups.csv: unknown company '{c}'")
    for s in data["scenarios"]:
        for c in s["shocks"]:
            if c not in ids:
                problems.append(f"scenarios.json: unknown company '{c}' in {s['name']}")
    return problems
