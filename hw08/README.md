# HW8: Wildcat Capital Insights (Streamlit)

**Live app:** TODO: paste your Streamlit Community Cloud URL here (public; tested in an incognito window)

MIS3060 Business Intelligence with AI · Extends Assignment 7 (Power BI) and ICE 13.
The managing director's request: *"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."*

## Pages

| Page | Question it answers | Assignment 7 page it replaces or extends |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from (markets or new money), and which tiers and regions drove it? | **Replaces** Page 1 *Growth Drivers*: same KPI cards, flows vs. market split (now a waterfall), split by tier and region; adds an AUM trend |
| **Advisor Explorer** | How is each advisor doing, who prices away from the firm, and who are one advisor's biggest clients? | **Extends** Page 2 *Segment Detail*: the drill moves from tier to advisor (scorecard + `selectbox` drill with KPIs, trend and top 10 clients) |
| **Client Explorer** | Which clients match my criteria, and is one client beating its benchmark? | **New**: page filters, client list with CSV download, return vs. benchmark detail |
| **About** | What does each KPI mean, what are the limits, and what is the 2024 story? | **New**: KPI definitions, limitations, audited AI-assisted summary |

The sidebar filters (Year, Client tier, Region) are shared by every page and keep their values when you switch pages. Every page shows a caption with the active filters. Design notes: `spec.md` and `design/powerbi_to_streamlit_map.md`.

## Folder structure

```
hw08/
├── streamlit_app.py        entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              growth_overview.py · advisor_explorer.py · client_explorer.py · about.py
├── wildcat/
│   ├── data.py             load_tables(), build_monthly(), client_snapshots()  (no Streamlit)
│   ├── metrics.py          KPI functions + money()                             (no Streamlit)
│   └── charts.py           Plotly chart builders shared by the pages           (no Streamlit)
├── tests/test_metrics.py   pytest, expected values = my Assignment 6 verified numbers
├── conftest.py             empty: lets pytest import wildcat/
├── data/wildcat/           the six Wildcat Capital Clean CSVs
├── design/                 Power BI page screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/            one screenshot per app page (2024, default filters)
├── .streamlit/config.toml  theme (a copy is also at the repo root for Community Cloud)
├── requirements.txt · .gitignore · spec.md · README.md
└── claude/ai_use_log.md
```

## How to run locally

From the `hw08/` folder in VS Code's terminal:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Mac: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## How to test

```bash
pip install pytest     # once
pytest -q              # run from hw08/
```

Output:

```
...............                                                          [100%]
15 passed in 0.66s
```

The tests call `wildcat/metrics.py` only (never the app). They cover 2024 firm KPIs (Ending AUM, Total Fees, Net Flows, Effective Fee Rate, Ending Clients, Fee Yield), the 2024 growth split (Market Change, Organic Growth), the UHNW segment (the Assignment 7 drill-through cards), the tier and region splits, a **trap test** (Ending AUM ≠ the sum of monthly AUM: $12.73B, not $135.46B), the **first-year test** (2020 has no prior year: NaN / "n/a", not zero), suspect-return exclusion in alpha, the Alpha Signal thresholds, and `money()` for negatives and missing values.

## App check (2024, default filters: all tiers, all regions)

| On-screen number (Growth Overview) | Assignment 6 verified value | Assignment 7 Power BI (2024, all regions) | Match |
|---|---|---|---|
| Ending AUM **$12.73B** (+19.6% vs 2023) | 12,729,572,078.86 (YoY 0.195830) | $12.73bn, 19.58% | ✅ |
| Net Flows **$77.5M** | 77,513,055.26 | $77.5M | ✅ |
| Market Change **$2.01B** | 2,007,087,286.60 | $2.01bn | ✅ |

Screenshots: `screenshots/` (one per page). Side-by-side Power BI vs. Streamlit: `design/side_by_side.png`.

## Deployment

- Streamlit Community Cloud, main file `hw08/streamlit_app.py`, public.
- `hw08/requirements.txt` lists every package the app imports (streamlit, pandas, plotly, numpy).
- Community Cloud reads the theme only from the repo root, so `.streamlit/config.toml` is copied to `mis3060-bi-ai/.streamlit/config.toml`.
- All paths are built from the code file's location (`Path(__file__).resolve().parent.parent / "data" / "wildcat"`), so the app runs the same locally and in the cloud.
- `hw08/.gitignore` keeps `.venv/` and `__pycache__/` out and lets the CSVs in (the repo-wide `.gitignore` skips `*.csv`).

## Claude Code review findings

TODO: run Claude Code on the whole `hw08/` folder (correctness of balances vs. flows, caching, empty states, deployment readiness) and log at least three findings here.

| # | What Claude Code flagged | Fix / won't fix | Reason / what I changed |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

## Known limitations

- Synthetic data; Market Change includes dividends, fees and other cash effects, not just market performance.
- About 3% of client-month returns are flagged as suspect; they are excluded from every alpha number.
- Streamlit has no right-click drill-through; drills use the sidebar filters and `selectbox` pickers.
- The Client Explorer list shows balances at the last month of the selected year, so a client who left during the year does not appear (no client left in 2024).
- The About page summary is static text for 2024 (firm level); it does not change with the filters.
- The app sleeps after a period of inactivity on Community Cloud; the first load after that takes a few seconds.
