# ICE13 notes (Delia)

## Checkpoint results (all checked)

| Checkpoint | Expected | App / check_data.py |
|---|---|---|
| 2a monthly table | 4,500 rows x 11 cols, 2020-01-01 to 2024-12-01, 0 duplicates, 0 missing | same |
| 2b / 3 2024 all | $12.73B (+19.6%), $48.7M (+15.0%), $77.5M (+0.0%), 45.5 bps | same |
| 5 2024 HNW only | $2.55B, $13.9M, $25.2M, 65.0 bps | same |
| 5 2024 Northeast only | $4.53B, $17.5M, $32.2M, 46.2 bps | same |
| 5 2022 all | $9.31B (-7.0%), $42.4M (+8.0%), $75.6M, 45.7 bps | same |
| 5 no tier / 2020 | warning, no crash / values with no % change | same |
| 6 top advisor 2024 | Jeffery Wagner, $3.18M, 42.1 bps | same |
| 7 vs Power BI (2024, all) | $12.73bn, $77.5M, $2.01bn, 0.73%, 19.58% | $12.73B, $77.5M, $2.01B, 0.73%, +19.6% |

## Task 7: what Streamlit could not reproduce exactly

- **KPI table -> cards.** Power BI shows the five KPIs as one table row; the app uses six cards (the four ICE13 KPIs plus Market Change and Organic Growth Rate). "AUM YoY %" is the % under Ending AUM instead of its own column.
- **Slicers -> sidebar.** The year and region slicers sit in a sidebar instead of on the canvas, and the app adds a Client tier filter.
- **Drill-through.** My Power BI page drills through to a Segment Detail page by tier. Streamlit has no drill-through; the closest option is changing the Client tier filter.
- **Chart titles.** Same insight-title idea, but the app builds the titles from the data, so the wording changes with the filters (e.g. it doesn't include "Retail leaned most on new money").
- **Number format.** Power BI shows "bn", the app shows "B"; values are the same.
- The Trend, Fees by tier and Top advisors tabs are extra (ICE13 Task 6); they are not on my Power BI page.

## Task 8: review

The review found that in a year when AUM fell (2022) the dollar axes started at $0, so the negative Market Change bars were cut off, and the tier title said a tier "drove growth" when every tier lost AUM. Fixed: the axis now includes negative values, and the titles say "lost the least" in that case. Re-checked 2022 and 2024 afterwards. Everything else (filtered data everywhere, ending AUM only from the last month, cached loading, relative path, empty-selection warning) checked out.

## Exit ticket A (draft, put in your own words)

Streamlit reruns the whole script every time I click a filter. `@st.cache_data` saves the loaded monthly table the first time, so later clicks reuse it. Without it, every click would read about 300,000 CSV rows again and rebuild the table, so the app would take seconds to respond to each click.

## Exit ticket B (draft, put in your own words)

They could disagree if one tool adds AUM across months (e.g. a SUM over the year gives about $135.5B instead of $12.73B) or uses different filters. To find out which is right, I set both to the same filters, then check the raw data for one month by hand (sum of aum for December 2024 in fact_portfolio_snapshot) and compare that with both numbers, like the reconciliation in Assignment 6.
