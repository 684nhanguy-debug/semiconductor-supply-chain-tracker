"""Plotly charts with one consistent, minimal style."""
import plotly.graph_objects as go

from src.network_view import COUNTRY_COLORS, damage_style

INK = "#1F2328"
MUTED = "#667085"
GRID = "#EAECF0"
BLUE = "#3B5BDB"
RED = "#D63C3C"
LEVEL_COLORS = {"Highly concentrated": "#D63C3C", "Moderately concentrated": "#EF7D22",
                "Competitive": "#98A2B3"}


def _style(fig, height=360, title=None):
    fig.update_layout(
        template="simple_white", height=height, title=title,
        font=dict(family="Inter, Helvetica, Arial, sans-serif", size=14, color=INK),
        margin=dict(l=10, r=10, t=50 if title else 10, b=10),
        legend=dict(orientation="h", y=1.08, x=0), hoverlabel=dict(font_size=13),
    )
    fig.update_xaxes(gridcolor=GRID, showgrid=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, showgrid=True, linecolor=GRID)
    return fig


def timeline_chart(rows, buffer_weeks):
    weeks = [r["week"] for r in rows]
    fig = go.Figure()
    fig.add_vrect(x0=0, x1=buffer_weeks, fillcolor="#F2F4F7", line_width=0,
                  annotation_text="inventory cushion", annotation_position="top left",
                  annotation_font_color=MUTED)
    fig.add_trace(go.Scatter(x=weeks, y=[r["ai_chips"] * 100 for r in rows], name="Global AI chip supply lost",
                             line=dict(color=RED, width=3), hovertemplate="Week %{x}: %{y:.0f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=weeks, y=[r["data_centers"] * 100 for r in rows], name="Cloud AI capacity lost",
                             line=dict(color=BLUE, width=3, dash="dot"),
                             hovertemplate="Week %{x}: %{y:.0f}%<extra></extra>"))
    fig.update_yaxes(title="% lost", rangemode="tozero", ticksuffix="%")
    fig.update_xaxes(title="Weeks after the shock")
    return _style(fig, 340)


def hhi_chart(table):
    t = table.sort_values("hhi")
    fig = go.Figure(go.Bar(
        x=t["hhi"], y=t["step"], orientation="h",
        marker_color=[LEVEL_COLORS[l] for l in t["level"]],
        text=[f"{h:,}" for h in t["hhi"]], textposition="outside",
        hovertemplate="%{y}<br>HHI %{x:,}<extra></extra>"))
    fig.add_vline(x=2500, line_dash="dash", line_color=MUTED,
                  annotation_text="2,500 = highly concentrated", annotation_position="bottom right",
                  annotation_font_color=MUTED)
    fig.update_xaxes(title="HHI (0 = many small firms, 10,000 = monopoly)", range=[0, 11000])
    return _style(fig, 40 * len(t) + 80)


def tornado_chart(rows):
    rows = list(reversed(rows))
    labels = [r["arrow"] for r in rows]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=[r["low"] * 100 for r in rows], orientation="h",
                         name="weight −20%", marker_color="#98A2B3",
                         hovertemplate="%{y}: %{x:+.1f} pts<extra>weight −20%</extra>"))
    fig.add_trace(go.Bar(y=labels, x=[r["high"] * 100 for r in rows], orientation="h",
                         name="weight +20%", marker_color=RED,
                         hovertemplate="%{y}: %{x:+.1f} pts<extra>weight +20%</extra>"))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title="Change in global AI chip supply lost (percentage points)", ticksuffix=" pts")
    return _style(fig, 36 * len(rows) + 90)


def country_chart(rows):
    rows = sorted(rows, key=lambda r: r["ai_chips"])
    fig = go.Figure(go.Bar(
        y=[r["country"] for r in rows], x=[r["ai_chips"] * 100 for r in rows], orientation="h",
        marker_color=[COUNTRY_COLORS.get(r["country"], "#868E96") for r in rows],
        text=[f"{r['ai_chips']:.0%}" for r in rows], textposition="outside",
        hovertemplate="%{y}: %{x:.0f}% of AI chip supply<extra></extra>"))
    fig.update_xaxes(title="Global AI chip supply lost if every factory there stops", range=[0, 110],
                     ticksuffix="%")
    return _style(fig, 46 * len(rows) + 80)


def damage_bar(rows):
    """Most damaged companies, colored with the damage scale."""
    rows = list(reversed(rows))
    fig = go.Figure(go.Bar(
        y=[r["name"] for r in rows], x=[r["damage"] * 100 for r in rows], orientation="h",
        marker_color=[damage_style(r["damage"])[0] for r in rows],
        text=[f"{r['damage']:.0%}" for r in rows], textposition="outside",
        hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
    fig.update_xaxes(range=[0, 115], ticksuffix="%", title="Output lost")
    return _style(fig, 30 * len(rows) + 70)
