"""Semiconductor Supply Chain Tracker: knock out part of the AI chip supply chain and watch
the damage ripple downstream. Run with:  streamlit run app.py
"""
import pandas as pd
import streamlit as st

from src import charts, hhi, impact, market, methodology, model as M, network_view, story
from src.data import check_data, load_all

st.set_page_config(page_title="Semiconductor Supply Chain Tracker", page_icon="🔗", layout="wide")

st.markdown("""
<style>
  .block-container {padding-top: 2.2rem; max-width: 1500px;}
  div[data-testid="stMetric"] {background: #F5F6F8; border-radius: 12px; padding: 14px 18px;}
  div[data-testid="stMetricValue"] {font-size: 2.1rem;}
  .headline {font-size: 1.35rem; font-weight: 650; margin: 0.2rem 0 0.9rem 0;}
  .legend span {display: inline-block; margin-right: 18px; font-size: 0.92rem; color: #475467;}
  .legend i {display: inline-block; width: 14px; height: 14px; border-radius: 4px;
             margin-right: 6px; vertical-align: -2px;}
  .note {color: #667085; font-size: 0.9rem;}
</style>""", unsafe_allow_html=True)


# ---------- data and cached calculations ----------

@st.cache_data
def get_data():
    return load_all()


DATA = get_data()
COMPANIES = DATA["companies"]
NAMES = COMPANIES["name"].to_dict()
TICKER_NAMES = (COMPANIES[COMPANIES["ticker"] != ""].groupby("ticker")["name"]
                .agg(lambda n: " / ".join(sorted(set(n)))).to_dict())
EXTRA_TICKER_NAMES = {"ASX": "ASE", "0981.HK": "SMIC"}


def with_names(df):
    """Put a readable company name in front of each ticker."""
    if df.empty:
        return df
    df = df.copy()
    df.insert(0, "company", df["ticker"].map(lambda t: TICKER_NAMES.get(t, EXTRA_TICKER_NAMES.get(t, t))))
    return df


def settings_from(key):
    backups_on, combine, buffer_weeks = key
    return M.Settings(backups_on=backups_on, combine=combine, buffer_weeks=buffer_weeks,
                      timeline_weeks=DATA["assumptions"]["timeline_weeks"])


@st.cache_data(show_spinner=False)
def compute(shocks_key, settings_key, recovery):
    s = settings_from(settings_key)
    shocks = dict(shocks_key)
    G = M.build_graph(DATA, s)
    damage = M.run(DATA, G, shocks, s)
    rows = M.timeline(DATA, G, shocks, s, recovery)
    return damage, rows


@st.cache_data(show_spinner=False)
def compute_fixes(shocks_key, settings_key, recovery):
    return M.evaluate_fixes(DATA, dict(shocks_key), settings_from(settings_key), recovery)


@st.cache_data(show_spinner=False)
def compute_sensitivity(shocks_key, settings_key):
    return M.sensitivity(DATA, dict(shocks_key), settings_from(settings_key))


@st.cache_data(show_spinner=False)
def compute_countries(settings_key):
    return M.country_exposure(DATA, settings_from(settings_key))


def pct(x):
    return f"−{x:.0%}" if x >= 0.005 else "0%"


def event_tag_for(shocks):
    """Pick the closest real past event for the stock comparison, by where the hit companies are."""
    countries = COMPANIES.loc[list(shocks), "country"].value_counts()
    top = countries.index[0] if len(countries) else ""
    return {"Taiwan": "taiwan", "Japan": "japan", "South Korea": "korea"}.get(top, "export_ban")


# ---------- sidebar: choose a scenario ----------

def sidebar():
    ss = st.session_state
    ss.setdefault("saved", {})
    sb = st.sidebar
    sb.header("Scenario")
    mode = sb.radio("How do you want to break the chain?",
                    ["Knock out one company", "Real-world preset", "Story mode", "Build your own", "Saved scenarios"],
                    label_visibility="collapsed")
    scenario = None
    default_recovery = DATA["assumptions"]["default_recovery_weeks"]["value"]

    if mode == "Knock out one company":
        options = list(COMPANIES.sort_values(["column", "name"]).index)
        cid = sb.selectbox("Company to knock out", options, index=options.index("TSMC"),
                           format_func=lambda c: f"{NAMES[c]}  ·  {COMPANIES.loc[c, 'step']}")
        sev = sb.slider("Severity: share of its output lost", 0, 100, 100, 5, format="%d%%")
        scenario = {"shocks": {cid: sev}, "recovery": default_recovery,
                    "label": f"Knocking out {NAMES[cid]} ({sev}%)", "event_tag": event_tag_for({cid: 1})}

    elif mode == "Real-world preset":
        names = [p["name"] for p in DATA["scenarios"]]
        p = DATA["scenarios"][names.index(sb.selectbox("Preset", names))]
        sb.caption(p["description"])
        scale = sb.slider("Scale the whole scenario", 0, 100, 100, 5, format="%d%%",
                          help="100% = the preset as designed; lower it to test a milder version.")
        scenario = {"shocks": {c: round(v * scale / 100) for c, v in p["shocks"].items()},
                    "recovery": p["recovery_weeks"], "label": p["name"], "event_tag": p["event_tag"],
                    "basis": p["basis"], "source": p["source"], "url": p["url"]}

    elif mode == "Story mode":
        text = sb.text_area("Make up a disaster", value=ss.get("story_text", ""), height=110,
                            placeholder="A giant monster lands in Japan and heads for TSMC.")
        sb.caption("Only the places and how bad it is matter — the cause is just for fun.")
        if sb.button("Read my story", width="stretch"):
            shocks, stops = story.parse(text, DATA["keywords"], COMPANIES)
            ss.story_text, ss.story_parsed, ss.story_stops = text, shocks, stops
            ss.pop("story_active", None)
        parsed = ss.get("story_parsed")
        if parsed is not None and not parsed:
            sb.warning(DATA["keywords"]["no_effect_message"])
            sb.caption("Want to hit something? Build it by hand instead:")
            picked = sb.multiselect("Companies", list(COMPANIES.index), format_func=NAMES.get, key="story_manual")
            parsed = {c: 50 for c in picked}
        if parsed:
            sb.markdown("**Here's what I understood**")
            for st_ in ss.get("story_stops", []):
                if st_["targets"]:
                    found = ", ".join(st_["companies"] + st_["places"])
                    sb.caption(f"Stop {st_['stop']}: {found} → {st_['severity']}%")
            tuned = {c: sb.slider(NAMES[c], 0, 100, int(v), 5, format="%d%%", key=f"sv_{c}")
                     for c, v in sorted(parsed.items(), key=lambda x: -x[1])}
            if sb.button("Run scenario", type="primary", width="stretch"):
                ss.story_active = tuned
        if ss.get("story_active"):
            shocks = ss.story_active
            scenario = {"shocks": shocks, "recovery": default_recovery, "label": "Your story",
                        "event_tag": event_tag_for(shocks), "story": ss.get("story_text", "")}

    elif mode == "Build your own":
        picked = sb.multiselect("Companies to hit", list(COMPANIES.sort_values(["column", "name"]).index),
                                default=["TSMC_COWOS", "SKHYNIX"], format_func=NAMES.get)
        shocks = {c: sb.slider(NAMES[c], 0, 100, 60, 5, format="%d%%", key=f"b_{c}") for c in picked}
        rec = sb.slider("Weeks for the hit companies to recover", 1, 104, default_recovery)
        if shocks:
            scenario = {"shocks": shocks, "recovery": rec, "label": "Custom scenario",
                        "event_tag": event_tag_for(shocks)}

    else:
        if not ss.saved:
            sb.info("No saved scenarios yet. Run one, then name and save it below.")
        else:
            name = sb.selectbox("Saved scenario", list(ss.saved))
            scenario = ss.saved[name]

    sb.divider()
    sb.header("View")
    backups_on = sb.toggle("Backup suppliers absorb part of the loss", value=True)
    country_view = sb.toggle("Color by country (where the factories are)", value=False)
    with sb.expander("Advanced assumptions"):
        combine = st.radio("When several suppliers are hit",
                           ["Keep the worst hit (default)", "Add the hits (capped at 100%)"])
        buffer_weeks = st.slider("Inventory cushion (weeks)", 0, 16,
                                 int(DATA["assumptions"]["inventory_buffer_weeks"]["value"]),
                                 help="Commerce Dept.: buyers held ~40 days of chips before the 2021 shortage.")
    settings_key = (backups_on, "sum" if combine.startswith("Add") else "max", float(buffer_weeks))

    if scenario and scenario["shocks"]:
        sb.divider()
        name = sb.text_input("Name this scenario to save it", placeholder="e.g. Monster in Japan")
        if sb.button("Save scenario", width="stretch", disabled=not name):
            ss.saved[name] = {**scenario, "label": name}
            sb.success(f"Saved “{name}” for this session.")
    return scenario, settings_key, country_view


# ---------- main page ----------

def legend(country_view):
    if country_view:
        items = network_view.COUNTRY_COLORS.items()
    else:
        items = [(label, color) for _, color, _, label in network_view.DAMAGE_BINS]
    html = "".join(f"<span><i style='background:{c}'></i>{l}</span>" for l, c in items)
    extra = "<span><i style='background:#fff;border:3px solid #101828'></i>Knocked out directly</span>"
    st.markdown(f"<div class='legend'>{html}{extra}</div>", unsafe_allow_html=True)


def dashboard():
    scenario, settings_key, country_view = sidebar()
    st.title("Semiconductor Supply Chain Tracker")
    st.markdown("<div class='note'>Knock out any part of the AI chip supply chain and watch the damage "
                "flow downstream. Simplified model built from public data — not a prediction.</div>",
                unsafe_allow_html=True)

    if not scenario or not scenario["shocks"]:
        st.info("Pick a scenario in the sidebar to start. In story mode, write a disaster and press "
                "**Read my story**, then **Run scenario**.")
        G = M.build_graph(DATA, settings_from(settings_key))
        legend(country_view)
        st.iframe(network_view.build_html(DATA, G, {}, set(),
                                          "country" if country_view else "damage"), height=660)
        return

    shocks = {c: v / 100 for c, v in scenario["shocks"].items() if v > 0}
    shocks_key = tuple(sorted(shocks.items()))
    damage, rows = compute(shocks_key, settings_key, scenario["recovery"])
    summ = M.summary(DATA, damage)
    ts = M.timeline_stats(rows)

    if scenario.get("story"):
        head = story.headline(scenario["story"], summ["ai_chips"], DATA["keywords"])
    else:
        head = f"{scenario['label']} removes {summ['ai_chips']:.0%} of global AI chip supply"
    st.markdown(f"<div class='headline'>{head}</div>", unsafe_allow_html=True)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Global AI chip supply", pct(summ["ai_chips"]),
              help="AI chip makers' damage, weighted by their share of data center AI processors (after backups ramp up).")
    c2.metric("Cloud AI capacity", pct(summ["data_centers"]),
              help="The five big clouds' damage, weighted by cloud market share.")
    c3.metric("Companies hit", f"{summ['companies_hit']} of {len(COMPANIES)}")
    c4.metric("Worst week", pct(ts["peak"]), delta=f"at week {ts['peak_week']}", delta_color="off",
              delta_arrow="off", chart_data=[round(r["ai_chips"] * 100, 1) for r in rows], chart_type="area",
              help="Peak loss of AI chip supply on the timeline, before backups and recovery kick in.")
    rec = f"week {ts['recovered_week']}" if ts["recovered_week"] is not None else f"> {len(rows) - 1} wks"
    c5.metric("Back under 5%", rec, help="When the loss of AI chip supply falls back below 5%.")

    legend(country_view)
    G = M.build_graph(DATA, settings_from(settings_key))
    st.iframe(network_view.build_html(DATA, G, damage, set(shocks),
                                      "country" if country_view else "damage"), height=660)
    st.caption("Hover a company to highlight its suppliers (blue) and customers (purple); hover an arrow "
               "for its weight and source. Scroll to zoom, drag to pan. Network colors assume backups "
               "have fully ramped up; the timeline below shows how it unfolds.")
    if scenario.get("basis"):
        st.caption(f"Why these numbers: {scenario['basis']} Source: [{scenario['source']}]({scenario['url']})")

    with st.expander("How it unfolds over time", expanded=True):
        st.plotly_chart(charts.timeline_chart(rows, settings_key[2]), width="stretch")
        st.caption(f"Customers draw down ~{settings_key[2]:.0f} weeks of inventory first (US Commerce Dept.: "
                   f"~40 days before the 2021 shortage), the hit companies recover over "
                   f"{scenario['recovery']} weeks, and backups ramp up meanwhile.")

    with st.expander("What it means for everyday products"):
        st.caption("Estimates based on each product's reliance on the hit companies. Price context comes "
                   "from the real 2021 chip shortage and is for scale, not a forecast.")
        items = impact.product_impacts(DATA, damage)
        cols = st.columns(3)
        for i, p in enumerate(items):
            with cols[i % 3]:
                st.markdown(f"**{p['icon']} {p['product']}**")
                st.markdown(f"Shortage: **{p['shortage_pct']:.0f}%** · {p['level']}")
                st.caption(p["what_it_means"] + (f" Source: [{p['source']}]({p['url']}), {p['source_date']}." if p["url"] else ""))

    with st.expander("Stock impact"):
        tickers = tuple(sorted({COMPANIES.loc[c, "ticker"] for c, d in damage.items()
                                if d >= 0.05 and COMPANIES.loc[c, "ticker"]}))
        live = market.live_prices(tickers)
        st.markdown("**Live prices of affected companies** (Yahoo Finance, refreshed every 5 minutes)")
        if live.empty:
            st.warning("Couldn't load live prices right now.")
        else:
            st.dataframe(with_names(live), hide_index=True, width="stretch",
                         column_config={"price": st.column_config.NumberColumn(format="%.2f"),
                                        "change_1d_pct": st.column_config.NumberColumn("1-day change", format="%+.2f%%")})
        events = DATA["events"][DATA["events"]["tag"] == scenario["event_tag"]]
        st.markdown("**How these stocks actually moved after similar past events** — historical "
                    "examples, not predictions")
        for _, ev in events.iterrows():
            moves = market.event_moves(ev["date"], tuple(ev["tickers"].split(";")))
            st.markdown(f"*{ev['date']} — {ev['event']}.* {ev['what_happened']}. [Source]({ev['url']})")
            if moves.empty:
                st.caption("Price history unavailable for this event.")
            else:
                st.dataframe(with_names(moves), hide_index=True, width="stretch",
                             column_config={"move_1d_pct": st.column_config.NumberColumn("1 day after", format="%+.1f%%"),
                                            "move_5d_pct": st.column_config.NumberColumn("5 days after", format="%+.1f%%")})

    with st.expander("Backup suppliers"):
        b = DATA["backups"]
        rows_b = [{"knocked out": NAMES[c], "alternatives": b.loc[c, "alternatives"],
                   "can absorb": b.loc[c, "absorb_share"], "ramp-up (weeks)": int(b.loc[c, "ramp_weeks"]),
                   "status": b.loc[c, "status"], "why": b.loc[c, "basis"],
                   "source": f"{b.loc[c, 'source']} ({b.loc[c, 'source_date']})", "link": b.loc[c, "url"]}
                  for c in shocks if c in b.index]
        if rows_b:
            st.dataframe(pd.DataFrame(rows_b), hide_index=True, width="stretch",
                         column_config={"can absorb": st.column_config.ProgressColumn(format="%.2f", min_value=0, max_value=1),
                                        "link": st.column_config.LinkColumn()})
        else:
            st.caption("No backup data for the knocked-out companies.")

    with st.expander("Recommendations: what would reduce the damage"):
        fixes = compute_fixes(shocks_key, settings_key, scenario["recovery"])
        if not fixes:
            st.caption("No modeled fixes target the companies in this scenario.")
        for f in fixes:
            st.markdown(f"**{f['fix']}**  \nGlobal AI chip supply lost: {f['static_before']:.0%} → "
                        f"**{f['static_after']:.0%}** (after backups ramp) · average over "
                        f"{len(rows) - 1} weeks: {f['avg_before']:.0%} → **{f['avg_after']:.0%}**")
            st.caption(f["basis"])

    with st.expander("Which assumptions matter most (sensitivity check)"):
        base, sens = compute_sensitivity(shocks_key, settings_key)
        if not sens:
            st.caption("No estimated weight changes this result.")
        else:
            st.caption(f"Each estimated weight nudged −20% and +20% one at a time. Base result: "
                       f"{base:.0%} of global AI chip supply lost. Wide bars = assumptions that matter most.")
            st.plotly_chart(charts.tornado_chart(sens), width="stretch")
            biggest = sens[0]["swing"]
            conf = "high" if biggest < 0.05 else "medium" if biggest < 0.15 else "low"
            st.markdown(f"Confidence in the headline number: **{conf}** — the most sensitive weight "
                        f"moves it by up to {biggest * 100:.1f} percentage points.")

    with st.expander("Country exposure"):
        st.caption("What happens if every company with major factories in one country stops (100%).")
        st.plotly_chart(charts.country_chart(compute_countries(settings_key)), width="stretch")

    with st.expander("Most damaged companies"):
        top = sorted(((c, d) for c, d in damage.items() if d >= 0.005), key=lambda x: -x[1])[:15]
        st.plotly_chart(charts.damage_bar([{"name": NAMES[c], "damage": d} for c, d in top]), width="stretch")


def concentration():
    st.title("Market concentration")
    st.caption("How concentrated each step of the chain is, measured with HHI (sum of squared market "
               "shares). Above 2,500 = highly concentrated.")
    table = hhi.hhi_table(DATA["shares"])
    st.plotly_chart(charts.hhi_chart(table), width="stretch")
    st.dataframe(table, hide_index=True, width="stretch",
                 column_config={"hhi": st.column_config.NumberColumn("HHI", format="%d"),
                                "leader_share": st.column_config.NumberColumn("leader share", format="%.1f%%"),
                                "has_estimates": st.column_config.CheckboxColumn("uses estimates")})
    st.subheader("Market shares and sources")
    st.dataframe(DATA["shares"], hide_index=True, width="stretch",
                 column_config={"url": st.column_config.LinkColumn("link")})


problems = check_data(DATA)
if problems:
    st.error("Data file problems: " + "; ".join(problems[:5]))

nav = st.navigation([
    st.Page(dashboard, title="Shock simulator", icon="💥", default=True),
    st.Page(concentration, title="Concentration", icon="📊"),
    st.Page(lambda: methodology.render(DATA), title="Methodology", icon="📖", url_path="methodology"),
])
nav.run()
