"""Advisor Explorer: extends my Assignment 7 drill-through (Segment Detail) to advisors.

Question: How is each advisor doing, which advisors price away from the firm,
and who are one advisor's biggest clients?
"""

import math

import streamlit as st

from wildcat import charts, metrics as m

ctx = st.session_state["ctx"]
year, df, clients = ctx["year"], ctx["monthly"], ctx["clients"]

st.title("Advisor Explorer")
st.caption(ctx["caption"])

df_year = df[df["year"] == year]
if df_year.empty:
    st.warning("No data for this selection. Pick at least one client tier and one region in the sidebar.")
    st.stop()

# ---------------------------------------------------------------------------
# Scorecard: every advisor in the selection
# ---------------------------------------------------------------------------
card = m.advisor_scorecard(df_year)
firm_rate = m.effective_fee_rate_bps(df_year)
leader = card.iloc[0]
flagged = card[card["flag"] != "In line"]
st.subheader(
    f"{leader['advisor']} manages the most AUM ({m.money(leader['ending_aum'])}); "
    f"{len(flagged)} of {len(card)} advisors price 3+ bps away from the firm's {m.bps(firm_rate)}"
)

table = card.assign(ending_aum_m=card["ending_aum"] / 1e6)
st.dataframe(
    table[["advisor", "region", "ending_aum_m", "clients", "fee_rate_bps", "gap_bps", "flag"]],
    hide_index=True,
    width="stretch",
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.1fM", min_value=0, max_value=float(table["ending_aum_m"].max())),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate", format="%.1f bps",
                                                      help="Fees × 12 × 10,000 ÷ fee basis"),
        "gap_bps": st.column_config.NumberColumn("Gap vs. firm", format="%+.1f bps",
                                                 help=f"Advisor fee rate − firm fee rate ({m.bps(firm_rate)})"),
        "flag": st.column_config.TextColumn("Flag", help="Below / Above firm when the gap is 3 bps or more"),
    },
)
st.caption(f"Sorted by Ending AUM (largest first). Firm fee rate for this selection: {m.bps(firm_rate)}.")

# ---------------------------------------------------------------------------
# Drill into one advisor
# ---------------------------------------------------------------------------
st.divider()
options = card["advisor"].tolist()
if st.session_state.get("adv_pick") not in options:   # e.g. a region filter removed the advisor
    st.session_state["adv_pick"] = options[0]
name = st.selectbox("Drill into one advisor", options, key="adv_pick")
row = card[card["advisor"] == name].iloc[0]
adv_all_years = df[df["advisor_id"] == row["advisor_id"]]
adv = adv_all_years[adv_all_years["year"] == year]

split = m.growth_split(adv_all_years, year)
alpha = m.weighted_alpha(adv)
k1, k2, k3, k4, k5 = st.columns(5, border=True)
k1.metric("Ending AUM", m.money(split["ending_aum"]),
          None if math.isnan(split["aum_yoy"]) else f"{split['aum_yoy']:+.1%} vs {year - 1}")
k2.metric("Clients", f"{m.ending_clients(adv):,}")
k3.metric("Fee rate", m.bps(row["fee_rate_bps"]),
          None if math.isnan(row["gap_bps"]) else f"{row['gap_bps']:+.1f} bps vs firm",
          delta_color="off")
k4.metric("Net Flows", m.money(split["net_flows"]))
k5.metric("Weighted alpha", m.pct(alpha, 2), m.alpha_signal(alpha), delta_color="off",
          help="AUM-weighted active alpha in the last month; suspect returns excluded. "
               "Outperforming ≥ +2%, Lagging ≤ −2%.")

left, right = st.columns([3, 2])
with left:
    trend = m.aum_by_month(adv_all_years)
    st.markdown(f"**{name}'s AUM: {m.money(split['ending_aum'])} in December {year}**")
    st.plotly_chart(charts.aum_trend(trend, year, height=360), width="stretch")
with right:
    snaps = clients[(clients["advisor_id"] == row["advisor_id"]) & (clients["year"] == year)]
    top10 = m.top_clients(snaps, 10)
    share = top10["aum"].sum() / split["ending_aum"] if split["ending_aum"] else float("nan")
    st.markdown(f"**Top 10 clients hold {m.pct(share, 0)} of {name}'s AUM**")
    st.dataframe(
        top10.assign(aum_m=top10["aum"] / 1e6)[["client", "client_tier", "aum_m", "active_alpha_ytd"]],
        hide_index=True,
        width="stretch",
        column_config={
            "client": "Client",
            "client_tier": "Tier",
            "aum_m": st.column_config.ProgressColumn(
                "AUM", format="$%.1fM", min_value=0,
                max_value=float(top10["aum"].max() / 1e6) if len(top10) else 1.0),
            "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="percent"),
        },
    )
