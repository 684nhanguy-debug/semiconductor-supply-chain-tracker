"""Plotly charts. Each function takes plain pandas data and returns a figure."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src import config
from src import indicators as ind

GREEN = "#1a9850"
RED = "#d73027"
GREY = "#8c8c8c"
EVENT_COLORS = {"geopolitical": "#d95f02", "export_controls": "#7570b3",
                "chips_act": "#1b9e77", "capex": "#e7298a", "market": "#666666"}


def add_events(fig, events, start, row=None):
    """Draw each event after `start` as a dotted vertical line, colored by category."""
    if events is None or events.empty:
        return fig
    kwargs = {"row": row, "col": 1} if row else {}
    for _, event in events[events["date"] >= start].iterrows():
        color = EVENT_COLORS.get(event["category"], GREY)
        fig.add_vline(x=event["date"], line_dash="dot", line_color=color,
                      line_width=1, opacity=0.7, **kwargs)
    return fig


def candlestick(bars, ticker, events=None, days=252):
    """Price with 50/200-day MAs, volume and RSI(14), in three stacked panels."""
    close = bars["Close"]
    ma50 = ind.sma(close, config.MA_SHORT)
    ma200 = ind.sma(close, config.MA_LONG)
    rsi = ind.rsi(close, config.RSI_WINDOW)
    view = bars.index[-days:]  # compute on full history, then show the last 252 trading days

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.6, 0.18, 0.22],
                        subplot_titles=(f"{ticker} price", "Volume", "RSI(14)"))
    b = bars.loc[view]
    fig.add_trace(go.Candlestick(x=view, open=b["Open"], high=b["High"], low=b["Low"],
                                 close=b["Close"], name="Price"), row=1, col=1)
    fig.add_trace(go.Scatter(x=view, y=ma50.loc[view], name="50-day MA",
                             line=dict(color="#2c7fb8", width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=view, y=ma200.loc[view], name="200-day MA",
                             line=dict(color="#fdae61", width=1.5)), row=1, col=1)
    fig.add_trace(go.Bar(x=view, y=b["Volume"], name="Volume",
                         marker_color=GREY, showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=view, y=rsi.loc[view], name="RSI",
                             line=dict(color="#6a3d9a"), showlegend=False), row=3, col=1)
    for level in (30, 70):
        fig.add_hline(y=level, line_dash="dash", line_color=GREY, row=3, col=1)
    if events is not None:
        add_events(fig, events, view[0], row=1)
    fig.update_layout(height=700, xaxis_rangeslider_visible=False,
                      margin=dict(t=40, b=20), legend=dict(orientation="h", y=1.05))
    fig.update_yaxes(range=[0, 100], row=3, col=1)
    return fig


def chain_strip(perf_1m):
    """The supply chain left to right, each box green/red by its 1-month move."""
    groups = list(perf_1m.keys())
    fig = go.Figure()
    for i, group in enumerate(groups):
        value = perf_1m[group]
        color = GREY if np.isnan(value) else (GREEN if value >= 0 else RED)
        fig.add_shape(type="rect", x0=i * 1.3, x1=i * 1.3 + 1, y0=0, y1=1,
                      fillcolor=color, line=dict(width=0), opacity=0.85)
        text = "n/a" if np.isnan(value) else f"{value:+.1f}%"
        fig.add_annotation(x=i * 1.3 + 0.5, y=0.5, showarrow=False,
                           text=f"<b>{group}</b><br>{text}",
                           font=dict(color="white", size=14))
        if i < len(groups) - 1:
            fig.add_annotation(x=i * 1.3 + 1.25, y=0.5, ax=i * 1.3 + 1.05, ay=0.5,
                               xref="x", yref="y", axref="x", ayref="y",
                               showarrow=True, arrowhead=2, arrowwidth=2, text="")
    fig.update_xaxes(visible=False, range=[-0.1, len(groups) * 1.3 - 0.2])
    fig.update_yaxes(visible=False, range=[-0.05, 1.05])
    fig.update_layout(height=130, margin=dict(l=0, r=0, t=0, b=0),
                      plot_bgcolor="rgba(0,0,0,0)")
    return fig


def performance_bars(table):
    """Grouped bars: % change of each group and benchmark over each period."""
    fig = go.Figure()
    for period in table.columns:
        fig.add_trace(go.Bar(x=table.index, y=table[period], name=period))
    fig.update_layout(barmode="group", height=400, yaxis_title="% change",
                      margin=dict(t=20), legend=dict(orientation="h", y=1.1))
    return fig


def line(series, title, y_title, events=None, hline=None):
    """A simple line chart for one series, with optional event lines."""
    fig = go.Figure(go.Scatter(x=series.index, y=series, mode="lines", name=title))
    if hline is not None:
        fig.add_hline(y=hline, line_dash="dash", line_color=GREY)
    if events is not None:
        add_events(fig, events, series.index[0])
    fig.update_layout(title=title, height=300, yaxis_title=y_title,
                      margin=dict(t=40, b=20))
    return fig


def multi_line(frame, title, y_title, events=None, hline=None, height=380):
    """One line per column."""
    fig = go.Figure()
    for col in frame.columns:
        fig.add_trace(go.Scatter(x=frame.index, y=frame[col], mode="lines", name=col))
    if hline is not None:
        fig.add_hline(y=hline, line_dash="dash", line_color=GREY)
    if events is not None and not frame.empty:
        add_events(fig, events, frame.index[0])
    fig.update_layout(title=title, height=height, yaxis_title=y_title,
                      margin=dict(t=40, b=20), legend=dict(orientation="h", y=-0.15))
    return fig


def heatmap(table, title, unit="%", height=330):
    """Red-to-green heatmap centered on 0, with the value printed in each cell."""
    values = table.values.astype(float)
    limit = np.nanmax(np.abs(values)) if table.size else 1
    fig = go.Figure(go.Heatmap(
        z=values, x=list(table.columns), y=list(table.index),
        colorscale="RdYlGn", zmid=0, zmin=-limit, zmax=limit,
        text=np.round(values, 2), texttemplate="%{text:+.2f}" + unit,
        colorbar=dict(title=unit or "corr")))
    fig.update_layout(title=title, height=height, margin=dict(t=50, b=20))
    fig.update_yaxes(autorange="reversed")  # first row on top, matching the table order
    return fig


def lag_bars(profile, band, title):
    """Correlation at each lag, with the +/- noise band drawn as dashed lines."""
    colors = [GREY if abs(v) < band else (GREEN if v > 0 else RED) for v in profile]
    fig = go.Figure(go.Bar(x=[f"{k} wk" for k in profile.index], y=profile,
                           marker_color=colors))
    for level in (band, -band):
        fig.add_hline(y=level, line_dash="dash", line_color=GREY)
    fig.update_layout(title=title, height=300, yaxis_title="correlation",
                      margin=dict(t=40, b=20))
    return fig


def shock_bars(table, source, shock):
    """Implied move of each group for a shock in the source ticker."""
    colors = [GREEN if v >= 0 else RED for v in table["implied move (%)"]]
    fig = go.Figure(go.Bar(x=table["group"], y=table["implied move (%)"],
                           marker_color=colors,
                           text=[f"{v:+.1f}%" for v in table["implied move (%)"]],
                           textposition="outside"))
    fig.update_layout(title=f"If {source} moves {shock:+.0f}% in a day, the past year "
                            "implies...", height=380, yaxis_title="% move",
                      margin=dict(t=50, b=20))
    return fig


def volume_vs_prices(volume, prices):
    """Daily geopolitical headline count (bars) above TSM, EWT and USD/TWD."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                        subplot_titles=("Geopolitical headlines per day",
                                        "TSM and EWT (rebased to 100)", "USD/TWD"))
    fig.add_trace(go.Bar(x=volume.index, y=volume, name="Headlines",
                         marker_color="#d95f02"), row=1, col=1)
    for t in ["TSM", "EWT"]:
        if t in prices.columns:
            s = prices[t].dropna()
            fig.add_trace(go.Scatter(x=s.index, y=s / s.iloc[0] * 100, name=t), row=2, col=1)
    if "TWD=X" in prices.columns:
        s = prices["TWD=X"].dropna()
        fig.add_trace(go.Scatter(x=s.index, y=s, name="USD/TWD"), row=3, col=1)
    fig.update_layout(height=650, margin=dict(t=40, b=20),
                      legend=dict(orientation="h", y=-0.08))
    return fig


def equity_and_drawdown(returns):
    """Growth of $1 and drawdown for each strategy, two separate charts."""
    equity = (1 + returns).cumprod()
    drawdown = (equity / equity.cummax() - 1) * 100
    eq = multi_line(equity, "Growth of $1 (log scale)", "$", height=420)
    eq.update_yaxes(type="log")
    dd = multi_line(drawdown, "Drawdown from previous peak", "%", height=320)
    return eq, dd


def events_table_style(value):
    """Color helper for event-reaction tables (used with pandas Styler)."""
    if pd.isna(value):
        return ""
    return f"color: {GREEN if value >= 0 else RED}"
