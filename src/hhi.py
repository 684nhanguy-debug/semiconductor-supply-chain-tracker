"""Market concentration with the Herfindahl-Hirschman Index (HHI).

HHI = sum of each company's market share squared, with shares in percent.
  One company with 100% -> 100^2 = 10,000 (monopoly).
  Ten companies with 10% each -> 10 x 10^2 = 1,000.
Above 2,500 counts as highly concentrated (US DOJ/FTC 2010 merger guidelines).
"""
import pandas as pd

HIGH = 2500
MODERATE = 1500


def level(hhi):
    if hhi > HIGH:
        return "Highly concentrated"
    if hhi >= MODERATE:
        return "Moderately concentrated"
    return "Competitive"


def hhi_table(shares):
    """One row per supply-chain step, riskiest (highest HHI) first.

    Only named companies are counted. The leftover 'others' are many small firms,
    so leaving them out barely changes HHI (it makes it a slight underestimate).
    """
    rows = []
    for step, g in shares.groupby("step", sort=False):
        hhi = float((g["share_pct"] ** 2).sum())
        leader = g.loc[g["share_pct"].idxmax()]
        rows.append({
            "step": step,
            "hhi": round(hhi),
            "level": level(hhi),
            "leader": leader["company"],
            "leader_share": leader["share_pct"],
            "companies_listed": len(g),
            "has_estimates": bool((g["status"] == "estimate").any()),
        })
    return pd.DataFrame(rows).sort_values("hhi", ascending=False).reset_index(drop=True)
