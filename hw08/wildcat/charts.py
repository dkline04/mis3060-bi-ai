"""Plotly chart builders shared by the pages (no Streamlit code here).

Week 11 rules used everywhere: one accent color (blue) for the part of the
story that matters, grey for everything else, bars start at zero, bars sorted,
dollar axes in $M / $B.
"""

import math

import plotly.graph_objects as go

from wildcat import metrics as m

BLUE = "#118DFF"   # the one accent color (same blue as the Power BI report)
GREY = "#C8C8C8"   # everything else
DARK = "#404040"   # text and totals


def money_axis(fig, axis="y", values=None):
    """Dollar tick labels ($500M, $1.00B) on an axis that always includes zero."""
    if values is None:
        values = [v for trace in fig.data for v in (trace[axis] or []) if v is not None]
    values = [v for v in values if not (isinstance(v, float) and math.isnan(v))]
    if not values:
        return fig
    low, top = min(0, min(values)), max(0, max(values))
    span = (top - low) or 1
    step = 10 ** (len(str(int(span / 4))) - 1)  # a round step, about 4-5 ticks
    for nice in (1, 2, 2.5, 5, 10):
        if span / (step * nice) <= 5:
            step *= nice
            break
    first, last = math.floor(low / step), math.ceil(top / step)
    ticks = [i * step for i in range(first, last + 1)]
    fig.update_layout(**{f"{axis}axis": dict(
        tickvals=ticks, ticktext=["$0" if t == 0 else m.money(t) for t in ticks],
        range=[low - 0.3 * span * (low < 0), top + 0.3 * span * (top > 0)])})
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10),
                      plot_bgcolor="white", font=dict(color=DARK))
    return fig


def growth_waterfall(split, year):
    """Waterfall: AUM Dec last year -> + net flows -> + market change -> AUM Dec this year.

    Built from bars with a floating base (instead of go.Waterfall) so that ONLY the
    Net Flows step gets the accent color; go.Waterfall colors every increase the same.
    """
    ly, flows, mc, now = (split["ending_aum_ly"], split["net_flows"],
                          split["market_change"], split["ending_aum"])
    labels = [f"AUM Dec {year - 1}", "Net Flows", "Market Change", f"AUM Dec {year}"]
    heights = [ly, flows, mc, now]
    bases = [0, ly, ly + flows, 0]
    colors = [GREY, BLUE, GREY, GREY]
    texts = [m.money(ly), ("+" if flows >= 0 else "") + m.money(flows),
             ("+" if mc >= 0 else "") + m.money(mc), m.money(now)]
    fig = go.Figure(go.Bar(
        x=labels, y=heights, base=bases, marker_color=colors,
        text=texts, textposition="outside", textfont=dict(color=DARK, size=13),
        cliponaxis=False, hovertemplate="%{x}: %{text}<extra></extra>",
    ))
    fig = _base(fig)
    fig.update_layout(showlegend=False, xaxis=dict(showgrid=False))
    return money_axis(fig, "y", values=[0, ly, now, ly + flows])


def split_bars(split, by):
    """Horizontal stacked bars per group: net flows (blue) + market change (grey), largest on top."""
    split = split.sort_values("aum_change")  # Plotly draws the first row at the bottom
    fig = go.Figure()
    fig.add_bar(y=split[by], x=split["net_flows"], name="Net Flows", orientation="h",
                marker_color=BLUE,
                customdata=[m.money(v) for v in split["net_flows"]],
                hovertemplate="%{y}<br>Net flows: %{customdata}<extra></extra>")
    fig.add_bar(y=split[by], x=split["market_change"], name="Market Change", orientation="h",
                marker_color=GREY,
                customdata=[m.money(v) for v in split["market_change"]],
                text=[m.money(v) for v in split["aum_change"]], textposition="outside",
                textfont=dict(color=DARK, size=12),
                hovertemplate="%{y}<br>Market change: %{customdata}<extra></extra>")
    fig = _base(fig)
    fig.update_layout(barmode="relative", legend=dict(orientation="h", y=-0.15))
    pos = split[["net_flows", "market_change"]].clip(lower=0).sum(axis=1)
    neg = split[["net_flows", "market_change"]].clip(upper=0).sum(axis=1)
    return money_axis(fig, "x", values=list(pos) + list(neg))


def aum_trend(trend, year, height=340):
    """AUM by month; the selected year is drawn in blue, the other years in grey."""
    fig = go.Figure()
    fig.add_scatter(x=trend["month"], y=trend["ending_aum"], mode="lines",
                    line=dict(color=GREY, width=2), name="Other years",
                    customdata=[m.money(v) for v in trend["ending_aum"]],
                    hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>")
    sel = trend[trend["month"].dt.year == year]
    fig.add_scatter(x=sel["month"], y=sel["ending_aum"], mode="lines+markers",
                    line=dict(color=BLUE, width=3), name=str(year),
                    customdata=[m.money(v) for v in sel["ending_aum"]],
                    hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>")
    fig = _base(fig, height)
    fig.update_layout(showlegend=False, xaxis=dict(showgrid=False))
    return money_axis(fig, "y", values=list(trend["ending_aum"]))


def return_vs_benchmark(history, client, benchmark):
    """Client return YTD (blue) vs. benchmark return YTD (grey) by month."""
    fig = go.Figure()
    fig.add_scatter(x=history["month"], y=history["benchmark_return_ytd"], mode="lines+markers",
                    line=dict(color=GREY, width=2, dash="dash"), name=benchmark,
                    hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>" + benchmark + "</extra>")
    fig.add_scatter(x=history["month"], y=history["return_ytd"], mode="lines+markers",
                    line=dict(color=BLUE, width=3), name=client,
                    hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Portfolio</extra>")
    fig = _base(fig, 340)
    fig.update_layout(yaxis=dict(tickformat=".0%", zeroline=True, zerolinecolor=GREY),
                      xaxis=dict(showgrid=False), legend=dict(orientation="h", y=-0.2))
    return fig
