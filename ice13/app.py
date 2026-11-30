# Review (Task 8): the review flagged that in a year when AUM fell (2022) the chart axes
# started at $0 and cut off the negative Market Change bars; I made the dollar axis include
# negative values, and the tier/region titles now say "lost the least" when every group lost AUM.
"""Wildcat Capital KPI app. Run with:  streamlit run app.py

The page only displays results. Every number comes from wildcat_data.py.
The layout follows my Power BI "Growth Drivers" page (HW7).
"""

import math

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import wildcat_data as wd

BLUE = "#118DFF"   # one accent color (as in Power BI)
GREY = "#C8C8C8"   # everything else

st.set_page_config(page_title="Wildcat Capital KPI Overview", layout="wide")


# Load the CSVs once; Streamlit reuses the result on every click.
@st.cache_data
def get_monthly():
    return wd.build_monthly(wd.load_tables())


monthly = get_monthly()

# ---------------------------------------------------------------------------
# Sidebar filters (the Power BI slicers)
# ---------------------------------------------------------------------------
years = sorted(monthly["year"].unique())
tiers = ["Retail", "HNW", "UHNW"]
regions = sorted(monthly["region"].unique())

st.sidebar.header("Filters")
year = st.sidebar.selectbox("Year", years, index=len(years) - 1)
sel_tiers = st.sidebar.multiselect("Client tier", tiers, default=tiers)
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

# THE filter: applied once here, reused by every card, chart and table below.
filtered = monthly[monthly["client_tier"].isin(sel_tiers) & monthly["region"].isin(sel_regions)]
this_year = filtered[filtered["year"] == year]
last_year = filtered[filtered["year"] == year - 1]

# ---------------------------------------------------------------------------
# Title, active filters, caveat
# ---------------------------------------------------------------------------
st.title("Wildcat Capital — KPI Overview")


def describe(chosen, everything):
    return "All" if set(chosen) == set(everything) else ", ".join(chosen) or "none"


st.caption(
    f"Filters: Year {year} · Tier: {describe(sel_tiers, tiers)} · "
    f"Region: {describe(sel_regions, regions)}"
)

if this_year.empty:
    st.warning("No data for this selection. Pick at least one client tier and one region.")
    st.stop()

has_prior = not last_year.empty
st.caption(
    "Market Change is the part of AUM change not explained by net new money. "
    "It includes investment performance plus dividends, fees and other cash effects."
)

# ---------------------------------------------------------------------------
# KPI cards (Power BI KPI row + the ICE13 fee KPIs)
# ---------------------------------------------------------------------------
aum_now, aum_prev = wd.ending_aum(this_year), wd.ending_aum(last_year)
fees_now, fees_prev = wd.total_fees(this_year), wd.total_fees(last_year)
flows_now, flows_prev = wd.net_flows(this_year), wd.net_flows(last_year)
fee_rate = wd.effective_fee_rate_bps(this_year)


def delta(now, prev):
    """'+19.6% vs 2023' or None (no arrow) when there is no prior year."""
    change = wd.pct_change(now, prev) if has_prior else None
    return None if change is None else f"{change:+.1%} vs {year - 1}"


c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Ending AUM", wd.money(aum_now), delta(aum_now, aum_prev),
          help="AUM in the last month of the selection (a balance, never added across months). "
               "The % is the Power BI 'AUM YoY %'.")
c2.metric("Net Flows", wd.money(flows_now), delta(flows_now, flows_prev),
          help="Deposits minus withdrawals.")
if has_prior:
    c3.metric("Market Change", wd.money(wd.market_change(this_year, last_year)))
    c4.metric("Organic Growth Rate", f"{wd.organic_growth_rate(this_year, last_year):.2%}",
              help="Net flows ÷ AUM at the start of the year.")
else:
    c3.metric("Market Change", "n/a", help="Needs the prior year.")
    c4.metric("Organic Growth Rate", "n/a", help="Needs the prior year.")
c5.metric("Total Fees", wd.money(fees_now), delta(fees_now, fees_prev))
c6.metric("Effective Fee Rate", f"{fee_rate:.1f} bps",
          help="Fees × 12 × 10,000 ÷ fee basis, from sums.")

# ---------------------------------------------------------------------------
# Growth drivers: the three Power BI charts, side by side
# ---------------------------------------------------------------------------


def money_axis(fig, axis="y", values=None):
    """Dollar labels ($500M, $1.0B) on an axis that includes zero, with room for bar labels."""
    if values is None:
        values = [v for trace in fig.data for v in trace[axis]]
    low, top = min(0, min(values)), max(0, max(values))
    span = (top - low) or 1
    step = 10 ** (len(str(int(span / 4))) - 1)  # pick a round step so there are about 4-5 ticks
    for nice in (1, 2, 2.5, 5, 10):
        if span / (step * nice) <= 5:
            step *= nice
            break
    first, last = math.floor(low / step), math.ceil(top / step)
    ticks = [i * step for i in range(first, last + 1)]
    fig.update_layout(**{f"{axis}axis": dict(
        tickvals=ticks, ticktext=["$0" if t == 0 else wd.money(t) for t in ticks],
        range=[low - 0.3 * span * (low < 0), top + 0.3 * span * (top > 0)])})
    return fig


def split_bars(split, by):
    """Horizontal stacked bars: net flows (blue) + market change (grey)."""
    split = split.sort_values("aum_change")  # largest ends up on top
    fig = go.Figure()
    fig.add_bar(y=split[by], x=split["net_flows"], name="Net Flows", orientation="h",
                marker_color=BLUE, hovertemplate="%{y}<br>Net flows: $%{x:,.0f}<extra></extra>")
    fig.add_bar(y=split[by], x=split["market_change"], name="Market Change", orientation="h",
                marker_color=GREY,
                text=[wd.money(v) for v in split["aum_change"]], textposition="outside",
                hovertemplate="%{y}<br>Market change: $%{x:,.0f}<extra></extra>")
    fig.update_layout(barmode="relative", height=380, margin=dict(l=10, r=40, t=10, b=10),
                      legend=dict(orientation="h", y=-0.15))
    # the axis must fit every bar end: positive pieces stack right, negative pieces stack left
    pos = split[["net_flows", "market_change"]].clip(lower=0).sum(axis=1)
    neg = split[["net_flows", "market_change"]].clip(upper=0).sum(axis=1)
    return money_axis(fig, "x", values=list(pos) + list(neg))


if has_prior:
    aum_change = aum_now - aum_prev
    mkt = wd.market_change(this_year, last_year)
    g1, g2, g3 = st.columns(3)

    with g1:
        st.markdown(
            f"**{year} AUM grew {wd.money(aum_change)}: "
            f"{flows_now / aum_change:.0%} came from new money, "
            f"{mkt / aum_change:.0%} from markets**"
            if aum_change > 0 else f"**{year} AUM changed {wd.money(aum_change)}**"
        )
        fig = go.Figure()
        fig.add_bar(x=["Net Flows"], y=[flows_now], marker_color=BLUE,
                    text=[wd.money(flows_now)], textposition="outside")
        fig.add_bar(x=["Market Change"], y=[mkt], marker_color=GREY,
                    text=[wd.money(mkt)], textposition="outside")
        fig.update_layout(showlegend=False, height=380, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(money_axis(fig), width="stretch")

    with g2:
        by_tier = wd.growth_split(this_year, last_year, "client_tier")
        top = by_tier.iloc[0]
        if top["aum_change"] > 0:
            st.markdown(f"**{top['client_tier']} clients drove most of {year} AUM growth "
                        f"({wd.money(top['aum_change'])})**")
        else:
            st.markdown(f"**Every tier lost AUM in {year}; {top['client_tier']} lost the least**")
        st.plotly_chart(split_bars(by_tier, "client_tier"), width="stretch")

    with g3:
        by_region = wd.growth_split(this_year, last_year, "region")
        top = by_region.iloc[0]
        if top["aum_change"] > 0:
            st.markdown(f"**{top['region']} added the most AUM in {year} "
                        f"({wd.money(top['aum_change'])})**")
        else:
            st.markdown(f"**Every region lost AUM in {year}; {top['region']} lost the least**")
        st.plotly_chart(split_bars(by_region, "region"), width="stretch")
else:
    st.info(f"{year} is the first year in the data, so there is no prior year to split growth into "
            "net flows and market change.")

# ---------------------------------------------------------------------------
# Tabs: Trend, Fees by tier, Top advisors
# ---------------------------------------------------------------------------
tab_trend, tab_fees, tab_top = st.tabs(["Trend", "Fees by tier", "Top advisors"])

with tab_trend:
    trend = wd.ending_aum_by_month(filtered)  # adds AUM within each month only
    last = trend.iloc[-1]
    year_end = trend.groupby(trend["month"].dt.year)["ending_aum"].last()
    dips = [str(y) for y, change in year_end.diff().items() if change < 0]
    fig = px.line(trend, x="month", y="ending_aum", markers=True,
                  title=f"Ending AUM by month: {wd.money(last['ending_aum'])} in "
                        f"{last['month']:%b %Y}" + (f", with a dip in {', '.join(dips)}" if dips else ""),
                  labels={"month": "", "ending_aum": "Ending AUM"})
    fig.update_traces(line_color=BLUE, hovertemplate="%{x|%b %Y}<br>$%{y:,.0f}<extra></extra>")
    st.plotly_chart(money_axis(fig), width="stretch")

with tab_fees:
    tier_fees = wd.fees_by_tier(this_year)
    top_tier = tier_fees.iloc[0]["client_tier"]
    colors = [BLUE if t == top_tier else GREY for t in tier_fees["client_tier"]]
    fig = go.Figure(go.Bar(
        y=tier_fees["client_tier"], x=tier_fees["fees"], orientation="h", marker_color=colors,
        text=[wd.money(v) for v in tier_fees["fees"]], textposition="outside",
        hovertemplate="%{y}: $%{x:,.0f}<extra></extra>",
    ))
    fig.update_layout(title=f"{top_tier} generates the most fees in {year}", showlegend=False,
                      yaxis=dict(autorange="reversed"), height=350)
    st.plotly_chart(money_axis(fig, "x"), width="stretch")

with tab_top:
    top10 = wd.top_advisors(this_year, 10)
    leader = top10.iloc[0]
    fig = px.bar(top10, x="fees", y="advisor", orientation="h",
                 title=f"{leader['advisor']} earned the most fees in {year} ({wd.money(leader['fees'])})",
                 labels={"fees": "Fees", "advisor": ""})
    fig.update_traces(marker_color=[BLUE] + [GREY] * (len(top10) - 1),
                      hovertemplate="%{y}: $%{x:,.0f}<extra></extra>")
    fig.update_layout(yaxis=dict(autorange="reversed"), height=420)
    st.plotly_chart(money_axis(fig, "x"), width="stretch")

    st.dataframe(
        top10,
        hide_index=True,
        width="stretch",
        column_config={
            "advisor": "Advisor",
            "region": "Region",
            "fees": st.column_config.NumberColumn("Fees", format="dollar"),
            "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f"),
        },
    )
    st.download_button(
        "Download this table (CSV)",
        data=top10.to_csv(index=False).encode("utf-8"),
        file_name=f"top_advisors_{year}.csv",
        mime="text/csv",
    )
