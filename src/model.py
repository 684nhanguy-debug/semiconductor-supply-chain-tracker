"""The shock model: a directed graph of who depends on whom, and how damage flows.

Damage is a number from 0 (fine) to 1 (lost all output).
  - A knocked-out company starts at its severity (e.g. TSMC at 40% -> 0.4).
  - Backups can cover part of that loss, so less flows downstream.
  - Moving downstream in supply order, each company's hit = supplier damage x arrow weight,
    and if several suppliers are hit, the worst hit is kept ("max" rule).
"""
from dataclasses import dataclass, field

import networkx as nx


@dataclass
class Settings:
    backups_on: bool = True
    combine: str = "max"           # "max" (spec rule) or "sum" (add hits, capped at 1)
    buffer_weeks: float = 6.0      # weeks of inventory before shortages are felt
    timeline_weeks: int = 78
    absorb_override: dict = field(default_factory=dict)   # company -> absorb share (used by fixes)
    edge_factor: dict = field(default_factory=dict)       # (supplier, customer) -> multiplier


# ---------- building the graph ----------

def build_graph(data, settings=None):
    """Companies become nodes; each edges.csv row becomes an arrow supplier -> customer."""
    settings = settings or Settings()
    G = nx.DiGraph()
    for cid, row in data["companies"].iterrows():
        G.add_node(cid, **row.to_dict())
    for _, e in data["edges"].iterrows():
        factor = settings.edge_factor.get((e["supplier"], e["customer"]), 1.0)
        G.add_edge(e["supplier"], e["customer"],
                   weight=min(1.0, e["weight"] * factor),
                   status=e["status"], basis=e["basis"],
                   source=e["source"], source_date=e["source_date"], url=e["url"])
    if not nx.is_directed_acyclic_graph(G):
        raise ValueError("The supply graph has a loop; damage can't flow in one direction.")
    return G


def backup_cover(data, company, settings):
    """Share of a company's lost output that alternatives can absorb (0 if backups are off)."""
    if not settings.backups_on:
        return 0.0
    if company in settings.absorb_override:
        return settings.absorb_override[company]
    if company in data["backups"].index:
        return float(data["backups"].loc[company, "absorb_share"])
    return 0.0


def ramp_weeks(data, company):
    if company in data["backups"].index:
        return float(data["backups"].loc[company, "ramp_weeks"])
    return 26.0


# ---------- the core shock math ----------

def propagate(G, shocks, cover=None, combine="max"):
    """Flow damage down the graph.

    shocks: {company: severity 0-1} for the companies knocked out directly.
    cover:  {company: backup share 0-1}; only the knocked-out companies use it.
    Returns {company: damage 0-1} for every company.
    """
    cover = cover or {}
    damage = {n: 0.0 for n in G.nodes}
    passed = {}  # what each company passes on to its customers
    for node in nx.topological_sort(G):           # suppliers always come before customers
        hits = [passed[s] * G[s][node]["weight"] for s in G.predecessors(node)]
        if combine == "sum":
            incoming = min(1.0, sum(hits))
        else:
            incoming = max(hits, default=0.0)     # keep the worst hit
        own = shocks.get(node, 0.0)
        damage[node] = max(own, incoming)
        # Backups only soften a directly hit company's own loss before it flows on.
        own_after_backup = own * (1 - cover.get(node, 0.0))
        passed[node] = max(own_after_backup, incoming)
    return damage


def run(data, G, shocks, settings):
    """Static view: backups fully ramped up. Returns damage per company."""
    cover = {c: backup_cover(data, c, settings) for c in shocks}
    return propagate(G, shocks, cover, settings.combine)


# ---------- headline numbers ----------

def ai_chip_supply_hit(data, damage):
    """Share of global AI chip supply lost: each AI chip maker's damage x its market share."""
    shares = data["companies"]["ai_chip_share"]
    shares = shares[shares > 0]
    return float(sum(damage[c] * s for c, s in shares.items()) / shares.sum())


def data_center_hit(data, damage):
    """Data center AI capacity lost: damage of the five clouds, weighted by cloud share."""
    w = {k: v for k, v in data["assumptions"]["ai_capacity_weights"].items() if not k.startswith("_")}
    return float(sum(damage[c] * v for c, v in w.items()) / sum(w.values()))


def summary(data, damage, threshold=0.01):
    hit = {c: d for c, d in damage.items() if d >= threshold}
    return {
        "ai_chips": ai_chip_supply_hit(data, damage),
        "data_centers": data_center_hit(data, damage),
        "companies_hit": len(hit),
        "worst": max(hit, key=hit.get) if hit else None,
    }


# ---------- time and recovery ----------

def shock_at_week(severity, cover, ramp, buffer, recovery, week):
    """How much of a knocked-out company's lost output customers feel in a given week.

    - Inventory: customers draw down stockpiles first, so the felt loss grows from 0
      to full over `buffer` weeks.
    - Recovery: the company itself restores output evenly over `recovery` weeks.
    - Backups: alternatives ramp up over `ramp` weeks to cover `cover` of the gap.
    """
    remaining = severity * max(0.0, 1 - week / recovery) if recovery > 0 else 0.0
    felt = remaining * (min(1.0, week / buffer) if buffer > 0 else 1.0)
    covered = cover * (min(1.0, week / ramp) if ramp > 0 else 1.0)
    return felt * (1 - covered)


def buffer_for(data, company, settings):
    """Weeks before customers feel a loss: the inventory buffer, plus extra time for
    design tools and equipment, which keep working for months after their maker stops."""
    extra = data["assumptions"]["slow_onset_extra_weeks"]["value"]
    column = str(int(data["companies"].loc[company, "column"]))
    return settings.buffer_weeks + extra.get(column, 0)


def timeline(data, G, shocks, settings, recovery_weeks):
    """Run the model once per week. Returns a list of dicts (one per week)."""
    rows = []
    for week in range(settings.timeline_weeks + 1):
        weekly = {}
        for c, sev in shocks.items():
            cover = backup_cover(data, c, settings)
            weekly[c] = shock_at_week(sev, cover, ramp_weeks(data, c),
                                      buffer_for(data, c, settings), recovery_weeks, week)
        # Backups are already inside shock_at_week, so propagate without extra cover.
        damage = propagate(G, weekly, None, settings.combine)
        rows.append({"week": week,
                     "ai_chips": ai_chip_supply_hit(data, damage),
                     "data_centers": data_center_hit(data, damage)})
    return rows


def timeline_stats(rows, key="ai_chips"):
    """Peak loss, the week it happens, average loss, and weeks until back under 5%."""
    values = [r[key] for r in rows]
    peak = max(values)
    peak_week = values.index(peak)
    recovered = next((r["week"] for r in rows[peak_week:] if r[key] < 0.05), None)
    return {"peak": peak, "peak_week": peak_week,
            "average": sum(values) / len(values), "recovered_week": recovered}


# ---------- country view ----------

def country_exposure(data, settings):
    """Knock out every company with major factories in a country (100%) and measure the hit."""
    G = build_graph(data, settings)
    c = data["companies"]
    rows = []
    for country in sorted(c.loc[c["makes_here"] == 1, "country"].unique()):
        shocks = {cid: 1.0 for cid in c.index[(c["country"] == country) & (c["makes_here"] == 1)]}
        dmg = run(data, G, shocks, settings)
        rows.append({"country": country, "companies": len(shocks),
                     "ai_chips": ai_chip_supply_hit(data, dmg),
                     "data_centers": data_center_hit(data, dmg)})
    return sorted(rows, key=lambda r: -r["ai_chips"])


# ---------- recommendations ----------

def apply_fix(fix, settings, data):
    """Return a copy of settings with one recommendation applied."""
    s = Settings(settings.backups_on, settings.combine, settings.buffer_weeks,
                 settings.timeline_weeks, dict(settings.absorb_override), dict(settings.edge_factor))
    t = fix["type"]
    if t == "backup":
        s.absorb_override[fix["company"]] = fix["absorb_share"]
    elif t == "backup_many":
        for c in fix["companies"]:
            s.absorb_override[c] = fix["absorb_share"]
    elif t == "buffer":
        s.buffer_weeks = settings.buffer_weeks + fix["weeks"]
    elif t == "reweight_from":
        for _, e in data["edges"].iterrows():
            if e["supplier"] in fix["suppliers"]:
                key = (e["supplier"], e["customer"])
                s.edge_factor[key] = s.edge_factor.get(key, 1.0) * fix["factor"]
    return s


def evaluate_fixes(data, shocks, settings, recovery_weeks):
    """For each relevant fix, how much it reduces the static hit and the average hit over time."""
    G0 = build_graph(data, settings)
    base_static = ai_chip_supply_hit(data, run(data, G0, shocks, settings))
    base_avg = timeline_stats(timeline(data, G0, shocks, settings, recovery_weeks))["average"]
    out = []
    for fix in data["recommendations"]:
        if not set(fix["applies_to"]) & set(shocks):
            continue
        s = apply_fix(fix, settings, data)
        G = build_graph(data, s)
        static = ai_chip_supply_hit(data, run(data, G, shocks, s))
        avg = timeline_stats(timeline(data, G, shocks, s, recovery_weeks))["average"]
        out.append({"fix": fix["text"], "basis": fix["basis"],
                    "static_before": base_static, "static_after": static,
                    "avg_before": base_avg, "avg_after": avg})
    return sorted(out, key=lambda r: (r["avg_after"] - r["avg_before"]))


# ---------- sensitivity check ----------

def sensitivity(data, shocks, settings, nudge=0.2, top=10):
    """Nudge each estimated weight down and up 20% and see how much the AI chip hit moves."""
    G = build_graph(data, settings)
    base = ai_chip_supply_hit(data, run(data, G, shocks, settings))
    rows = []
    for _, e in data["edges"].iterrows():
        if e["status"] != "estimate":
            continue
        key = (e["supplier"], e["customer"])
        results = []
        for f in (1 - nudge, 1 + nudge):
            s = Settings(settings.backups_on, settings.combine, settings.buffer_weeks,
                         settings.timeline_weeks, dict(settings.absorb_override),
                         {**settings.edge_factor, key: settings.edge_factor.get(key, 1.0) * f})
            results.append(ai_chip_supply_hit(data, run(data, build_graph(data, s), shocks, s)))
        rows.append({"arrow": f"{e['supplier']} → {e['customer']}", "weight": e["weight"],
                     "low": results[0] - base, "high": results[1] - base,
                     "swing": abs(results[1] - results[0])})
    rows.sort(key=lambda r: -r["swing"])
    return base, [r for r in rows if r["swing"] > 1e-9][:top]
