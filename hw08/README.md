# HW8: Wildcat Capital Insights (Streamlit)

**Live app:** https://dkline04-mis3060-bi-ai-hw08streamlit-app-apjk8z.streamlit.app/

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

Two reviews of the whole `hw08/` folder (balances vs. flows, caching, empty states, deployment readiness), both on 2026-12-05:
- **Rows 1–5:** Claude, using its code tools in the chat session that built the app. It ran the tests and every page under every year × tier × region combination.
- **Rows 6–13:** **Claude Code, which I ran myself in VS Code** with the prompt in `claude/ai_use_log.md` (Prompt 4). It ran the 15 tests (all pass) and checked the data for edge cases.

| # | What the review flagged | Fix / won't fix | Reason / what I changed |
|---|---|---|---|
| 1 | **Wrong insight title with some filters.** When AUM grew but one part was negative (e.g. Retail, 2023: new money +$51.9M, markets −$8.3M), the Growth Overview title said "119% came from new money, −19% from markets". | **Fix** | The title now uses percent shares only when both parts are positive; otherwise it gives dollars ("new money $51.9M, markets −$8.3M"). |
| 2 | **Wrong tier title when no tier had inflows.** With UHNW + West in 2023, every tier had negative net flows, but the title still said one tier "brought the most new money". | **Fix** | It now says "no tier brought in net new money" in that case. |
| 3 | **`headless = true` in `config.toml`** stops `streamlit run` from opening the browser by itself on a laptop. | **Fix** | Removed the `[server]` section from both `config.toml` files. Community Cloud does not need it. |
| 4 | **Balances vs. flows and caching checked.** Ending AUM, clients and alpha use the last month only; flows and fees are summed; rates are recomputed from sums; data is read once through `@st.cache_data`. The per-page filtering of the 4,500-row table runs on every click and is not cached. | **Won't fix** | Filtering 4,500 rows takes milliseconds. Caching every filter combination would add code without a visible speed-up. |
| 5 | **KPI card values are cut off ("$12…") in a narrow window**, because the four cards share one row. | **Won't fix** | At normal laptop width the full values show (see `screenshots/`), and the app is meant for a desktop browser. |
| 6 | **Flow dates don't match balance dates** (Claude Code's top finding). The AUM change runs Dec 1 → Dec 1 (month-start snapshots), but Net Flows add up Jan 1 → Dec 31. In 2024, 1,149 deposits/withdrawals land after the Dec 1 balance, and Market Change absorbs the gap. | **Fix (documented)** | I kept the calculation so the app still matches my Assignment 6 and 7 numbers. I added this to the About page's data limitations. |
| 7 | **Flows after a client left.** 516 deposits/withdrawals (`is_post_departure_txn = 1`) are dated after the client's last snapshot. They add +$1.56M to 2023 net flows but never show up in AUM. | **Fix (documented)** | Kept, to match Assignment 6. Explained in the About page's data limitations. |
| 8 | **Client Explorer % label.** "X clients match; Y% beat their benchmark" always leaves suspect returns out of Y%, even when the list includes them. | **Fix** | When the two counts differ, the title now says "Y% of the N with reliable returns beat their benchmark". |
| 9 | **Possible "nan" in labels.** The YoY delta, the advisor gap and the firm fee rate would show "+nan%" or "nan bps" if a prior-year AUM or fee basis were 0 (it can't happen with today's data). | **Fix** | The delta is hidden when the value is missing, and the firm rate uses `m.bps()`, which shows "n/a". |
| 10 | **Latest changes not pushed yet.** Cloud runs the last pushed commit. | **Fix** | Committed and pushed all changes, screenshots included. |
| 11 | **Empty `app.py` at the repo root** (0 bytes, never committed). | **Won't fix (not committed)** | It is not part of `hw08/` and not used by Cloud (the main file is `hw08/streamlit_app.py`). I left it out of my commits. |
| 12 | **Package versions are minimums only** (I test locally on streamlit 1.68, pandas 3.0.6, plotly 7.1). | **Won't fix** | The assignment asks for minimum versions, and the live app was checked after deployment. Exact pins could fail if Cloud's Python version has no matching build. |
| 13 | **Caching notes:** `st.cache_data` hands back a copy on each rerun, the whole transactions file is loaded, the filtered tables sit in `st.session_state`, the cache doesn't watch the CSVs, and the page-only filters reset when you change pages. | **Won't fix** | All harmless at this data size (the data is fixed). The page filters resetting is intended; the shared sidebar filters persist. |

## Known limitations

- Synthetic data; Market Change includes dividends, fees and other cash effects, not just market performance.
- About 3% of client-month returns are flagged as suspect; they are excluded from every alpha number.
- Streamlit has no right-click drill-through; drills use the sidebar filters and `selectbox` pickers.
- The Client Explorer list shows balances at the last month of the selected year, so a client who left during the year does not appear (no client left in 2024).
- The About page summary is static text for 2024 (firm level); it does not change with the filters.
- Plotly charts have no alt text (my Power BI visuals did); the insight titles and captions describe each chart in words.
- The app sleeps after a period of inactivity on Community Cloud; the first load after that takes a few seconds.
