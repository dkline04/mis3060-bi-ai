"""Wildcat Capital Insights: entry point.  Run from hw08/ with:  streamlit run streamlit_app.py

This file does four things, then hands over to the page the user picked:
1. page config (wide layout, title)
2. loads the data ONCE through cached wrappers (pages never read a CSV)
3. draws the shared sidebar filters (Year, Client tier, Region), stored with
   key= in st.session_state so they keep their values on every page
4. st.navigation: Growth Overview, Advisor Explorer, Client Explorer, About
"""

import streamlit as st

from wildcat import data

st.set_page_config(page_title="Wildcat Capital Insights", page_icon="📈", layout="wide")


# ---------------------------------------------------------------------------
# 1. Load once (cached): Streamlit reruns this script on every click, but these
#    functions only really run the first time; afterwards the result is reused.
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def get_data():
    tables = data.load_tables()
    return data.build_monthly(tables), data.client_snapshots(tables)


monthly, client_snaps = get_data()

TIERS = ["Retail", "HNW", "UHNW"]
YEARS = sorted(int(y) for y in monthly["year"].unique())
REGIONS = sorted(monthly["region"].unique())

# ---------------------------------------------------------------------------
# 2. Shared sidebar filters (the Power BI slicers). key= puts each value in
#    st.session_state, so the selection survives switching pages.
# ---------------------------------------------------------------------------
st.session_state.setdefault("f_year", YEARS[-1])          # default: 2024
st.session_state.setdefault("f_tiers", TIERS)
st.session_state.setdefault("f_regions", REGIONS)

with st.sidebar:
    st.header("Filters")
    st.selectbox("Year", YEARS, key="f_year")
    st.multiselect("Client tier", TIERS, key="f_tiers")
    st.multiselect("Region", REGIONS, key="f_regions")
    st.caption("These filters apply to every page.")

year = st.session_state["f_year"]
sel_tiers = st.session_state["f_tiers"]
sel_regions = st.session_state["f_regions"]


def describe(chosen, everything):
    """'All', 'none' or a comma list, for the active-filter caption."""
    if set(chosen) == set(everything):
        return "All"
    return ", ".join(chosen) if chosen else "none"


# Everything a page needs, in one place. Tier and region are applied here once;
# each page picks the year (and any page-only filters) itself.
st.session_state["ctx"] = {
    "year": year,
    "tiers": sel_tiers,
    "regions": sel_regions,
    "first_year": YEARS[0],
    # Fixed option lists for the Client Explorer's page filters (from ALL data, so a
    # saved selection never falls outside the options when the sidebar changes).
    "risk_profiles": sorted(client_snaps["risk_profile"].dropna().unique()),
    "client_aum_max_m": float(client_snaps["aum"].max() // 1e6 + 1),
    "monthly": monthly[monthly["client_tier"].isin(sel_tiers) & monthly["region"].isin(sel_regions)],
    "clients": client_snaps[
        client_snaps["client_tier"].isin(sel_tiers) & client_snaps["region"].isin(sel_regions)
    ],
    "caption": (
        f"Active filters: Year {year} · Client tier: {describe(sel_tiers, TIERS)} · "
        f"Region: {describe(sel_regions, REGIONS)}"
    ),
}

# ---------------------------------------------------------------------------
# 3. Navigation
# ---------------------------------------------------------------------------
pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon=":material/person:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon=":material/group:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
]
st.navigation(pages).run()
