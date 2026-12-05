"""Growth Overview: rebuilds my Assignment 7 Power BI page "Growth Drivers".

Question: Where did growth come from, markets or new money, and which client
tiers and regions drove it?
"""

import math

import streamlit as st

from wildcat import charts, metrics as m

ctx = st.session_state["ctx"]
year, df = ctx["year"], ctx["monthly"]

st.title("Growth Overview")
st.caption(ctx["caption"])

this_year = df[df["year"] == year]
if this_year.empty:
    st.warning("No data for this selection. Pick at least one client tier and one region in the sidebar.")
    st.stop()

g = m.growth_split(df, year)
first_year = year == ctx["first_year"]

# ---------------------------------------------------------------------------
# KPI cards (Power BI KPI row)
# ---------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4, border=True)
c1.metric(
    "Ending AUM", m.money(g["ending_aum"]),
    None if math.isnan(g["aum_yoy"]) else f"{g['aum_yoy']:+.1%} vs {year - 1}",
    help="AUM in the last month of the year (a balance, never added across months). "
         "The % is AUM YoY %.",
)
c2.metric("Net Flows", m.money(g["net_flows"]),
          help="Deposits minus withdrawals over the year.")
c3.metric("Market Change", m.money(g["market_change"]),
          help="(Ending AUM − Ending AUM last year) − Net Flows. Needs the prior year.")
c4.metric("Organic Growth", m.pct(g["organic_growth"], 2),
          help="Net Flows ÷ Ending AUM last year. Needs the prior year.")

st.caption(
    "**Market Change caveat:** Market Change is the part of the AUM change not explained by "
    "net new money. It includes investment performance plus dividends, fees and other cash "
    "effects, so it is not pure market performance."
)

# ---------------------------------------------------------------------------
# Flows vs. market: firm, by tier, by region
# ---------------------------------------------------------------------------
if first_year:
    st.info(f"{year} is the first year in the data, so there is no prior year to split the "
            "AUM change into net flows and market change. Pick a later year to see the split.")
else:
    change = g["aum_change"]
    if change > 0 and g["net_flows"] >= 0 and g["market_change"] >= 0:
        flows_share = g["net_flows"] / change
        title = (f"{year} AUM grew {m.money(change)}: {flows_share:.0%} came from new money, "
                 f"{1 - flows_share:.0%} from markets")
    elif change > 0:
        # One part was negative, so "shares" would be below 0% or above 100%: give dollars instead.
        title = (f"{year} AUM grew {m.money(change)}: new money {m.money(g['net_flows'])}, "
                 f"markets {m.money(g['market_change'])}")
    else:
        title = (f"{year} AUM fell {m.money(-change)}: markets took "
                 f"{m.money(-g['market_change'])} while new money added {m.money(g['net_flows'])}")
    st.subheader(title)
    st.plotly_chart(charts.growth_waterfall(g, year), width="stretch")

    left, right = st.columns(2)
    with left:
        by_tier = m.growth_split_by(df, year, "client_tier")
        top = by_tier.iloc[0]
        if top["aum_change"] > 0:
            if by_tier["net_flows"].max() > 0:
                most_new = by_tier.loc[by_tier["net_flows"].idxmax(), "client_tier"]
                flows_note = f"{most_new} brought the most new money"
            else:
                flows_note = "no tier brought in net new money"
            st.markdown(f"**{top['client_tier']} clients drove most of the growth "
                        f"({m.money(top['aum_change'])}); {flows_note}**")
        else:
            st.markdown(f"**Every tier lost AUM in {year}; {top['client_tier']} lost the least**")
        st.plotly_chart(charts.split_bars(by_tier, "client_tier"), width="stretch")
    with right:
        by_region = m.growth_split_by(df, year, "region")
        top = by_region.iloc[0]
        if top["aum_change"] > 0:
            low, high = by_region["aum_yoy"].min(), by_region["aum_yoy"].max()
            spread = (f"regions grew {low:.1%} to {high:.1%}" if low > 0
                      else f"regions ranged from {low:+.1%} to {high:+.1%}")
            st.markdown(f"**{top['region']} added the most AUM ({m.money(top['aum_change'])}); "
                        f"{spread}**")
        else:
            st.markdown(f"**Every region lost AUM in {year}; {top['region']} lost the least**")
        st.plotly_chart(charts.split_bars(by_region, "region"), width="stretch")

# ---------------------------------------------------------------------------
# AUM trend
# ---------------------------------------------------------------------------
trend = m.aum_by_month(df)
year_end = trend.groupby(trend["month"].dt.year)["ending_aum"].last()
dips = [str(y) for y, d in year_end.diff().items() if d < 0]
st.markdown(
    f"**AUM reached {m.money(g['ending_aum'])} in December {year}"
    + (f"; from year end to year end, AUM fell only in {', '.join(dips)}**" if dips else "**")
)
st.plotly_chart(charts.aum_trend(trend, year), width="stretch")
st.caption(f"Each point is that month's AUM balance; {year} is highlighted in blue.")
