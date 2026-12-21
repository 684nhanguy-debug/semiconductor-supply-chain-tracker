"""Real-world impact: turn supply chain damage into everyday shortages and price pressure.

Shortage for a product = worst (company damage x how much the product relies on that company).
The price bands use real 2021 chip-shortage figures for scale only. All of it is an estimate.
"""


def product_impacts(data, damage):
    rows = []
    bands = data["products"]["price_bands"]
    for p in data["products"]["products"]:
        shortage = max((damage.get(c, 0) * w for c, w in p["exposure"].items()), default=0)
        pct = shortage * 100
        band = next(b for b in bands if pct < b["max_shortage"])
        drivers = sorted(((c, damage.get(c, 0) * w) for c, w in p["exposure"].items()),
                         key=lambda x: -x[1])
        rows.append({"product": p["name"], "icon": p["icon"], "shortage_pct": pct,
                     "level": band["label"], "what_it_means": band["text"],
                     "source": band["source"], "source_date": band["source_date"], "url": band["url"],
                     "main_driver": drivers[0][0] if drivers and drivers[0][1] > 0 else None,
                     "basis": p["basis"]})
    return rows
