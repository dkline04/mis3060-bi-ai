# Power BI → Streamlit map

Source: my Assignment 7 report, `hw07/dashboard/hw07.pbix`. Screenshots: `powerbi_page1_growth_drivers.png`, `powerbi_page2_segment_detail.png`.
Status key: **Same** = rebuilt as is · **Changed** = rebuilt differently (reason given) · **Added** = new in Streamlit.

## Page 1 "Growth Drivers" → Growth Overview (`app_pages/growth_overview.py`)

| Power BI visual | Fields / measures | Streamlit element | Status |
|---|---|---|---|
| Year slicer (dropdown, 2024) | `dim_date[year]` | sidebar `st.selectbox("Year", key="f_year")`, default 2024 | Same (moved to sidebar, shared by all pages) |
| Region slicer (dropdown, All) | `dim_advisor[region]` | sidebar `st.multiselect("Region", key="f_regions")` | Same (multi-select) |
| (none) | `dim_client[client_tier]` | sidebar `st.multiselect("Client tier", key="f_tiers")` | Added (replaces the tier drill-through) |
| Caveat text box | static text | `st.caption("Market Change caveat: …")` | Same |
| KPI row (one-row table) | Ending AUM, Net Flows, Market Change, Organic Growth Rate, AUM YoY % | 4 × `st.metric`; AUM YoY % is the delta on Ending AUM | Changed: real cards; YoY as the comparison |
| Clustered column chart, title = `[Page1 Insight Title]` | Net Flows, Market Change | Plotly waterfall (bars with a floating base) + dynamic insight title | Changed: waterfall shows LY → flows → market → this year |
| Stacked bar by tier, sorted | client_tier × Net Flows + Market Change | Plotly stacked bar (`barmode="relative"`), sorted, totals at bar ends | Same |
| Stacked bar by region, sorted | region × Net Flows + Market Change | Plotly stacked bar, sorted | Same |
| (none) | Ending AUM by month | Plotly line, all years, selected year in blue | Added |

## Page 2 "Segment Detail" (drill-through on tier) → Advisor Explorer (`app_pages/advisor_explorer.py`)

| Power BI visual | Fields / measures | Streamlit element | Status |
|---|---|---|---|
| Drill-through on `client_tier`, Keep all filters | — | sidebar tier filter (segment) + `st.selectbox("Drill into one advisor", key="adv_pick")` | Changed: Streamlit has no right-click drill-through; drill is by advisor |
| Back button | — | sidebar navigation (`st.navigation`) | Changed |
| Dynamic subtitle `[Page2 Subtitle]` | SELECTEDVALUE tier, year | `st.caption(active filters)` + insight titles | Same idea |
| KPI row | Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, AUM-Weighted Alpha, Alpha Signal | `st.metric` cards: Ending AUM (+YoY), Clients, Fee rate (+gap vs firm), Net Flows, Weighted alpha (+signal) | Changed: per advisor |
| AUM trend line, `[Trend Insight Title]` | date hierarchy × Ending AUM | Plotly line for the advisor, all years, selected year in blue | Same idea |
| Top 10 clients table with data bars | first_name, last_name, Ending AUM, Net Flows; Top N = 10 | `st.dataframe` with `ProgressColumn` for AUM (the data-bar look) | Same idea, per advisor |
| (none) | all advisors | scorecard `st.dataframe`: AUM, clients, fee rate, gap vs firm, flag (`st.column_config`) | Added |

## New pages

| Streamlit page | Elements | Status |
|---|---|---|
| Client Explorer | page filters (risk profile `multiselect`, AUM range `slider`, exclude-suspect `checkbox`); KPI cards; client list `st.dataframe`; `st.download_button` (CSV); client `selectbox`; return vs. benchmark Plotly line | Added |
| About | KPI definitions table, data limitations, audited AI-assisted summary + audit table | Added |
