# HW8 App Spec: Wildcat Capital Insights

> The managing director's request: **"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."**
>
> Design spec: my Assignment 7 Power BI report (`design/powerbi_page1_growth_drivers.png`, `design/powerbi_page2_segment_detail.png`). Truth: my Assignment 6 verified values.

---

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director | Where did this year's AUM growth come from (markets or new money), and which client tiers and regions drove it? |
| **Advisor Explorer** | Managing director, head of advisors | How is each advisor doing, which advisors price away from the firm, and who are one advisor's biggest clients? |
| **Client Explorer** | Advisors, client service | Which clients match my criteria, and is one client's portfolio beating its benchmark? |
| **About** | Anyone, especially a first-time user or a reviewer | What does each KPI mean, what are the data's limits, and what is the 2024 story in words? |

## 2. Design from Power BI

The full visual-by-visual map is in [`design/powerbi_to_streamlit_map.md`](design/powerbi_to_streamlit_map.md). Summary:

| Assignment 7 report page | Becomes | Visuals → Streamlit elements |
|---|---|---|
| Page 1 **Growth Drivers** | **Growth Overview** page | slicers → sidebar `selectbox` / `multiselect`; KPI row → 4 × `st.metric`; growth split column chart → Plotly waterfall (bars with a floating base); tier and region stacked bars → Plotly stacked bars; caveat text box → `st.caption` |
| Page 2 **Segment Detail** (drill-through on tier) | **Advisor Explorer** (drill on advisor) + sidebar Client tier filter | KPI row → `st.metric`; AUM trend line → Plotly line; Top 10 clients table → `st.dataframe` with `ProgressColumn` (the data-bar look) |
| (none) | **Client Explorer** | new: page filters, client list `st.dataframe`, `st.download_button`, return vs. benchmark Plotly line |
| (none) | **About** | new: KPI definitions, limitations, audited AI-assisted summary |

**Added beyond Power BI:**
- **Advisor drill-down** (scorecard for all advisors + `selectbox` drill), a level Power BI did not have.
- **Client Explorer** with risk-profile / AUM-range / suspect-return filters, a **CSV download** and a client detail view.
- **AUM trend on the overview** across all five years, with the selected year in blue.
- **Tests** (`pytest`) on every KPI function, so the numbers are checked every time the code changes.
- **Empty states**: a warning instead of an error when filters leave no data.

**Changed (and why):**
- **Drill-through → filters and a `selectbox`.** Streamlit has no right-click drill-through. Segment detail by tier is the sidebar Client tier filter; the new drill is by advisor, chosen in a `selectbox`.
- **KPI table → four cards.** Power BI showed a one-row table (Card (new) froze Apporto). Streamlit's `st.metric` is a real card, and AUM YoY % becomes the delta under Ending AUM, as the HW7 brief wanted.
- **Clustered column chart → waterfall.** In Power BI the waterfall needed an extra bridge table; in Plotly it is easy, and it shows *last year → + flows → + market → this year* in one picture. Only the Net Flows step is blue (the one accent).
- **"bn" → "B"** in number labels (`$12.73B`); the values are the same.

## 3. Data plan

| Page | Table(s) | Grain |
|---|---|---|
| Growth Overview | `monthly` from `build_monthly()` | month × client tier × advisor (4,500 rows) |
| Advisor Explorer | `monthly` (scorecard, KPIs, trend) + `client_snapshots()` (top 10 clients) | month × tier × advisor; client × month |
| Client Explorer | `client_snapshots()` | client × month (129,547 rows), the last month of the year for the list |
| About | none (static text and the metric definitions) | — |

Both tables are built once in `wildcat/data.py` from the six CSVs and cached in `streamlit_app.py` with `@st.cache_data`.

**Balances vs. flows**

| Measure | Kind | Rule |
|---|---|---|
| Ending AUM, Ending AUM LY, Ending clients, Avg AUM per client | **Balance** | last month in the selection; never summed across months |
| AUM-weighted alpha | **Balance-based rate** | Σ(AUM × alpha) ÷ Σ AUM in the last month, suspect returns excluded |
| Net Flows, Total Fees, Market Change | **Flow** | summed over the selection (Market Change = AUM change − Net Flows) |
| AUM YoY %, Organic Growth, Effective fee rate, Fee Yield, gap vs. firm | **Rate** | recomputed from sums, never averaged |

The first year (2020) has no prior year: YoY %, Market Change and Organic Growth are NaN and show **n/a**.

## 4. Shared state

| Filter | Where | Stored as | Applies to |
|---|---|---|---|
| Year | sidebar (`streamlit_app.py`) | `st.session_state["f_year"]` | every page |
| Client tier | sidebar | `st.session_state["f_tiers"]` | every page |
| Region | sidebar | `st.session_state["f_regions"]` | every page |
| Advisor (drill) | Advisor Explorer only | `st.session_state["adv_pick"]` | Advisor Explorer |
| Risk profile, AUM range, exclude suspect returns | Client Explorer only | `c_risk`, `c_aum`, `c_suspect` | Client Explorer |
| Client (detail) | Client Explorer only | `st.session_state["c_pick"]` | Client Explorer |

Every page shows a caption with the active sidebar filters; the Client Explorer adds a second caption with its page filters. If a filter change removes the advisor or client picked in a drill, the page falls back to the first one in the list instead of erroring.
