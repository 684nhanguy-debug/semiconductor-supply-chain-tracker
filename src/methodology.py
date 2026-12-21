"""The Methodology page. Tables and worked examples are built from the data files,
so this page updates itself when numbers change."""
import pandas as pd
import streamlit as st

from src import hhi, model as M
from src.data import COLUMNS


def _edge_table(data):
    c = data["companies"]["name"]
    e = data["edges"].copy()
    e.insert(0, "arrow", c.reindex(e["supplier"]).values + " → " + c.reindex(e["customer"]).values)
    e["status"] = e["status"].str.capitalize()
    return e[["arrow", "weight", "status", "basis", "source", "source_date", "url"]]


def render(data):
    st.title("Methodology")
    st.caption("How every number in the dashboard is calculated, in plain language. "
               "Results come from a simplified model: they show what the data implies, not predictions.")

    st.header("1. The supply chain graph")
    st.markdown(
        f"The model has **{len(data['companies'])} companies** (nodes) and **{len(data['edges'])} "
        "dependency arrows** (edges). Arrows point **supplier → customer**. Each arrow has a "
        "**dependency weight from 0 to 1**: the share of the customer's AI output that would be lost "
        "if that supplier lost all its output and nothing replaced it.")
    st.markdown("Columns run left to right in supply order: " +
                " → ".join(COLUMNS.values()) + ". Packaging sits **before** chip designers "
                "because a designer like Nvidia can't ship a GPU until TSMC's CoWoS line has packaged "
                "the chip together with its HBM memory, so the designer depends on the packager. "
                "Companies with two very different businesses are split into two nodes "
                "(TSMC and TSMC CoWoS, Samsung Foundry and Samsung Memory, Intel and Intel Foundry).")

    st.header("2. Dependency weights")
    st.markdown(
        "Weights start from **market shares** (a supplier with ~30% of a market usually supports "
        "~30% of a customer's needs) and are raised when a supplier is **sole-source or hard to "
        "replace** (for example, only ASML makes EUV machines, and TSMC makes nearly all leading-edge "
        "AI chips). Companies rarely publish exact supplier dependencies, so **most weights are "
        "estimates**. Every one is marked as such, with its reasoning and source.")
    st.markdown("**Example:** Nvidia → TSMC = **1.0** because TSMC makes nearly all of Nvidia's AI "
                "chips (Nvidia's 10-K names TSMC as its main foundry; Taiwan holds 92% of sub-10nm "
                "capacity per SIA/BCG).")
    t = _edge_table(data)
    n_est = int((data["edges"]["status"] == "estimate").sum())
    n_share = int((data["edges"]["status"] == "share-based").sum())
    st.caption(f"{n_est} of {len(t)} weights are estimates (judgment backed by the cited source) and {n_share} are "
               "share-based (the weight equals a reported market share). This table is generated from data/edges.csv.")
    st.dataframe(t, hide_index=True, width="stretch", height=380,
                 column_config={"url": st.column_config.LinkColumn("link"),
                                "weight": st.column_config.NumberColumn(format="%.2f")})

    st.header("3. Market shares and concentration (HHI)")
    st.markdown("**HHI = sum of each company's market share squared** (shares in %). "
                "A monopoly scores 10,000; ten equal firms score 1,000. Above **2,500** is highly "
                "concentrated (US DOJ/FTC 2010 guidelines). Only named companies are counted; "
                "the many small 'other' firms add almost nothing, so HHI here is a slight underestimate.")
    g = data["shares"][data["shares"]["step"] == "Foundry"]
    parts = " + ".join(f"{s:g}²" for s in g["share_pct"])
    total = (g["share_pct"] ** 2).sum()
    st.markdown(f"**Worked example (foundry):** {parts} = **{total:,.0f}** → {hhi.level(total).lower()}.")
    st.dataframe(data["shares"], hide_index=True, width="stretch", height=300,
                 column_config={"url": st.column_config.LinkColumn("link")})

    st.header("4. Shock math")
    st.markdown(
        "1. The knocked-out company starts at its **severity** (TSMC at 40% → 0.4).\n"
        "2. Companies are processed in **supply order** (a topological sort), so every supplier is "
        "done before its customers.\n"
        "3. Each customer's hit from one supplier = **supplier damage × arrow weight**.\n"
        "4. If several suppliers are hit, the **worst hit is kept** (the max rule). An advanced option "
        "adds hits together instead, capped at 100%.")
    s = M.Settings(backups_on=False)
    G = M.build_graph(data, s)
    d = M.run(data, G, {"ASML": 1.0}, s)
    w1, w2 = G["ASML"]["TSMC"]["weight"], G["TSMC"]["NVDA"]["weight"]
    st.markdown(f"**Worked example (live from the data):** ASML 100% → TSMC = 1.0 × {w1:.2f} = "
                f"**{d['TSMC']:.0%}** → Nvidia = {d['TSMC']:.2f} × {w2:.2f} = **{d['NVDA']:.0%}**.")
    st.markdown(
        "**Headline numbers.** *Global AI chip supply lost* = each AI chip maker's damage weighted by its "
        "share of data center AI processors (Futurum: Nvidia 85%, AMD 6%, custom chips ~9% split as an "
        "estimate). *Data center AI capacity lost* = the five clouds' damage weighted by cloud market "
        "share (Synergy Research Q3 2025; Meta given Google's weight as an estimate).")

    st.header("5. Severity, backups and recovery over time")
    st.markdown(
        "- **Severity** (0-100%) is how much output the knocked-out company loses.\n"
        "- **Backups**: each company has alternatives that can absorb a share of its lost output "
        "(`absorb_share`), ramping up over `ramp_weeks`. In the network view backups are fully ramped: "
        "a company passes on severity × (1 − absorb_share).\n"
        "- **Timeline**: customers first draw down inventory. Before the 2021 shortage, buyers held a "
        "median of ~40 days (≈6 weeks) of chips (US Commerce Dept., Jan 2022), so the felt loss grows "
        "from 0 to full over the buffer. Design tools and equipment get ~20 extra weeks because "
        "installed tools and existing designs keep working (estimate). The hit company recovers "
        "evenly over the scenario's recovery time, and backups ramp up at the same time.")
    st.code("felt_loss(week) = severity × (1 − week/recovery) × min(1, week/buffer) × (1 − absorb × min(1, week/ramp))",
            language=None)
    b = data["backups"].reset_index()
    st.dataframe(b, hide_index=True, width="stretch", height=260,
                 column_config={"url": st.column_config.LinkColumn("link")})

    st.header("6. Prices and stocks")
    st.markdown(
        "- **Everyday products**: each product relies on some companies (estimated exposure weights). "
        "Shortage = worst (company damage × exposure). Under 10% is minor, 10-30% noticeable, "
        "over 30% severe. For scale only: in the 2021 chip shortage, US new-vehicle prices rose about "
        "12% and used cars about 37% in a year (BLS CPI, Dec 2021).\n"
        "- **Stocks**: live prices from Yahoo Finance (yfinance). The historical table shows how the "
        "same stocks actually moved 1 and 5 trading days after a similar real event, measured from the "
        "last close before it. These are examples of what happened, not predictions.")
    st.dataframe(data["events"], hide_index=True, width="stretch",
                 column_config={"url": st.column_config.LinkColumn("link")})

    st.header("7. Story mode")
    kw = data["keywords"]
    st.markdown(
        "Story mode uses **keyword matching only** (no AI). The story is split at path words; in each "
        "stop it finds company names and places, then the strongest action word sets the severity. "
        f"With no action word, the previous stop's severity is reused ({kw['default_severity']}% for the "
        f"first stop). Each later stop hits {kw['escalation_per_step']:.0%} harder than the base, "
        "capped at 100%. Places hit every company with major factories there.")
    sev = pd.DataFrame(sorted(kw["severity_words"].items(), key=lambda x: -x[1]),
                       columns=["action word", "severity %"])
    c1, c2 = st.columns(2)
    c1.markdown("**Action words**")
    c1.dataframe(sev, hide_index=True, width="stretch", height=300)
    c2.markdown("**Path words** (split the story into ordered stops)")
    c2.write(", ".join(f"“{p}”" for p in kw["path_words"]))
    c2.markdown("**Places**")
    for country, words in kw["places"].items():
        if country != "_regions":
            c2.write(f"**{country}:** {', '.join(words)}")
    c2.write("**Regions:** " + "; ".join(f"{r} → {', '.join(v)}" for r, v in kw["places"]["_regions"].items()))
    with st.expander("Company names and nicknames"):
        names = data["companies"]["name"]
        st.dataframe(pd.DataFrame([(names[c], ", ".join(v)) for c, v in kw["company_names"].items()],
                                  columns=["company", "keywords"]), hide_index=True, width="stretch")

    st.header("8. Sensitivity check")
    st.markdown("For the current scenario, every **estimated** weight is nudged down and up 20% one at "
                "a time, and the change in global AI chip supply lost is recorded. The arrows that move "
                "the result most are the assumptions worth checking first.")

    st.header("Limitations")
    st.markdown(
        "- **Most dependency weights are estimates.** Companies don't publish exact supplier "
        "dependencies, and market shares come from different years (2020-2026) and definitions.\n"
        "- **The max rule understates combined hits.** If two of a customer's suppliers are both hit, "
        "only the worst counts (try the 'add hits' option to see the other extreme).\n"
        "- **Static network view.** The colored network assumes backups are fully ramped. The timeline "
        "shows how damage builds and fades.\n"
        "- **No prices, contracts or demand response.** Buyers would bid up prices and governments would "
        "step in; the model only tracks physical supply.\n"
        "- **Simplified companies.** Many smaller suppliers (Siemens EDA, UMC, JCET, Cisco and more) "
        "appear only as backups or in market shares, not as nodes.\n"
        "- **Everything is a simplified model, not a prediction.** Historical stock moves are examples "
        "of what happened, not forecasts.")
