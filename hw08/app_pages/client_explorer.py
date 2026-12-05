"""Client Explorer: new in Assignment 8 (Power BI only had a top 10 clients table).

Question: Which clients match my criteria, and is one client's portfolio
beating its benchmark?
"""

import streamlit as st

from wildcat import charts, metrics as m

ctx = st.session_state["ctx"]
year, clients = ctx["year"], ctx["clients"]

st.title("Client Explorer")
st.caption(ctx["caption"])

base = m.clients_at_last_month(clients[clients["year"] == year])
if base.empty:
    st.warning("No data for this selection. Pick at least one client tier and one region in the sidebar.")
    st.stop()
as_of = base["month"].max()

# ---------------------------------------------------------------------------
# Page-only filters (they apply to this page only, on top of the sidebar)
# ---------------------------------------------------------------------------
risk_options = ctx["risk_profiles"]
max_m = ctx["client_aum_max_m"]
f1, f2, f3 = st.columns([2, 2, 1])
risks = f1.multiselect("Risk profile", risk_options, default=risk_options, key="c_risk")
aum_range = f2.slider("AUM range ($M)", 0.0, max_m, (0.0, max_m),
                      step=0.5, key="c_aum")
exclude_suspect = f3.checkbox("Exclude suspect returns", value=True, key="c_suspect",
                              help="Leave out clients whose return is flagged is_return_suspect = 1")

lst = base[
    base["risk_profile"].isin(risks)
    & base["aum"].between(aum_range[0] * 1e6, aum_range[1] * 1e6)
]
if exclude_suspect:
    lst = lst[lst["is_return_suspect"] == 0]

st.caption(
    f"Page filters: Risk profile: {'All' if set(risks) == set(risk_options) else ', '.join(risks) or 'none'}"
    f" · AUM ${aum_range[0]:,.1f}M to ${aum_range[1]:,.1f}M"
    f" · Suspect returns {'excluded' if exclude_suspect else 'included'}"
    f" · Balances as of {as_of:%b %Y}"
)
if lst.empty:
    st.warning("No clients match these filters. Widen the AUM range or add risk profiles.")
    st.stop()

# ---------------------------------------------------------------------------
# Client list + download
# ---------------------------------------------------------------------------
beat = m.share_beating_benchmark(lst)
n_reliable = int((lst["is_return_suspect"] == 0).sum())
if n_reliable == len(lst):
    st.subheader(f"{len(lst):,} clients match; {m.pct(beat, 0)} beat their benchmark in {year}")
else:  # suspect returns are shown in the list but never counted in the % (or the alpha)
    st.subheader(f"{len(lst):,} clients match; {m.pct(beat, 0)} of the {n_reliable:,} with reliable "
                 f"returns beat their benchmark in {year}")
k1, k2, k3 = st.columns(3, border=True)
k1.metric("Clients", f"{len(lst):,}")
k2.metric("AUM", m.money(lst["aum"].sum()))
k3.metric("Weighted alpha", m.pct(m.client_weighted_alpha(lst), 2),
          help="AUM-weighted active alpha YTD; suspect returns are always left out of this number.")

cols = ["client", "client_tier", "risk_profile", "advisor", "region", "benchmark", "aum",
        "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
st.dataframe(
    lst[cols].assign(aum=lst["aum"] / 1e6, is_return_suspect=lst["is_return_suspect"] == 1),
    hide_index=True,
    width="stretch",
    height=360,
    column_config={
        "client": "Client",
        "client_tier": "Tier",
        "risk_profile": "Risk profile",
        "advisor": "Advisor",
        "region": "Region",
        "benchmark": "Benchmark",
        "aum": st.column_config.NumberColumn("AUM", format="$%.2fM"),
        "return_ytd": st.column_config.NumberColumn("Return YTD", format="percent"),
        "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="percent"),
        "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="percent"),
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
)
st.download_button(
    "Download this list (CSV)",
    data=lst[cols].to_csv(index=False).encode("utf-8"),
    file_name=f"wildcat_clients_{year}.csv",
    mime="text/csv",
    icon=":material/download:",
)

# ---------------------------------------------------------------------------
# One client: return vs. benchmark
# ---------------------------------------------------------------------------
st.divider()
options = lst["client_id"].tolist()
labels = dict(zip(lst["client_id"], lst["client"] + " (" + lst["client_tier"] + ", " + lst["advisor"] + ")"))
if st.session_state.get("c_pick") not in options:
    st.session_state["c_pick"] = options[0]
cid = st.selectbox("Client detail", options, format_func=labels.get, key="c_pick")

history = clients[(clients["client_id"] == cid) & (clients["year"] == year)].sort_values("month")
last = history.iloc[-1]
gap = last["return_ytd"] - last["benchmark_return_ytd"]
verb = "beat" if gap >= 0 else "trailed"
st.subheader(f"{last['client']}'s portfolio {verb} the {last['benchmark']} by "
             f"{abs(gap) * 100:.1f} points in {year}")

d1, d2, d3, d4 = st.columns(4, border=True)
d1.metric("AUM", m.money(last["aum"]))
d2.metric("Return YTD", m.pct(last["return_ytd"]))
d3.metric(f"Benchmark ({last['benchmark']})", m.pct(last["benchmark_return_ytd"]))
d4.metric("Alpha YTD", m.pct(last["active_alpha_ytd"], 2), m.alpha_signal(last["active_alpha_ytd"]),
          delta_color="off")
st.plotly_chart(charts.return_vs_benchmark(history, last["client"], last["benchmark"]), width="stretch")
st.caption(f"{last['client_tier']} client · {last['risk_profile']} · advisor {last['advisor']} "
           f"({last['region']}). Returns are year-to-date, so they restart each January.")
n_suspect = int(history["is_return_suspect"].sum())
if n_suspect:
    st.warning(f"{n_suspect} month(s) of this client's {year} returns are flagged as suspect; "
               "read this chart with care.")
