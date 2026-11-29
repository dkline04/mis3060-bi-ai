# HW7: Where Did 2024 Growth Come From?

MIS3060 Business Intelligence with AI · Wildcat Capital two-page dashboard

## Folder structure

```
hw07/
├── README.md                 this file
├── design_plan.md            audience, wireframes, visual choices, interactions, prototypes, formatting measure
├── executive_summary.md      150–200 word summary + audit table
├── design/                   wireframe_page1.png, wireframe_page2.png
│   └── prototypes/           Claude's visual options (option1.png, option2.png, option3.png)
├── scripts/
│   ├── 00_make_extract.py    builds data/growth_extract.csv
│   └── 01_reconcile_kpis.py  reconciles Power BI vs pandas for 2024
├── data/
│   ├── growth_extract.csv    75 rows: year × client tier × region
│   └── README.md             balance vs flow labels
├── dashboard/
│   ├── hw07.pbix             the finished report
│   ├── hw07_measures.dax     all DAX added for HW7
│   ├── page1.png
│   └── page2.png             (shown after a drill-through)
├── reports/
│   ├── powerbi_values.csv
│   └── kpi_reconciliation.csv
└── claude/
    ├── design_critique.md
    ├── before.png
    └── after.png
```

## How to run

From the `hw07` folder, in VS Code's terminal:

```bash
python scripts/00_make_extract.py      # writes data/growth_extract.csv
python scripts/01_reconcile_kpis.py    # writes reports/kpi_reconciliation.csv and prints the extract check
```

Source data: the eight Wildcat Capital Clean CSVs in `../hw05/` (the same files the HW6 script reads). Requires Python 3 with pandas and numpy.

`01_reconcile_kpis.py` also writes `dashboard/powerbi_values_export.dax`. Run that query in Power BI's DAX query view, Copy > Entire table, and save it as `reports/powerbi_values.csv` (columns `measure, slice, value`, same as HW6), then run the script again.

Tolerance (same as HW6): 0.01 for currency, 0.0001 for ratios plus a 1e-6 relative check, exact for counts and text. Exit code 0 only when every row matches and the extract check passes.

## Claude Code review findings

### `00_make_extract.py`
| # | What Claude Code flagged | What I changed |
|---|---|---|
| 1 | The row-count check used `assert ... == 75`. Python skips asserts when run with `-O`, and the 75 was hard-coded. | Replaced it with an explicit check that raises an error if the row count is not years × tiers × regions. |
| 2 | The year grid comes from December snapshots, so net flows in a year with no December snapshot would silently drop out of the extract. | Added a warning that lists any such years. None in this data (2020–2024 all have December snapshots); the extract is unchanged. |

### `01_reconcile_kpis.py`
| # | What Claude Code flagged | What I changed |
|---|---|---|
| 1 | Fact rows whose client or advisor ID has no match get a blank tier or region with no warning. They would count in the firm totals but not in any tier or region row. `00_make_extract.py` checks this; this script did not. | Added the same check: the script stops with a message if any fact row has no tier or region. All rows match in this data. |
| 2 | Date filters use `<= 2024-12-31 00:00`, which would miss rows stamped later on Dec 31 if the dates had times. | No change: all `txn_date`, `fee_date` and `snapshot_date` values are dates with no time part (checked). |

## Reconciliation result (2024)

**43 rows compared, 43 match, 0 do not.** (Run on 2026-11-29 after the review fixes, Power BI values exported from hw07.pbix.) See `reports/kpi_reconciliation.csv`. Page 2 tier reconciled: UHNW (change `PAGE2_TIER` in the script to pick another).

## Extract check

**Extract check: 32 rows compared, 32 match, 0 do not.** (Run on 2026-11-22 and again on 2026-11-29.) Details in `reports/extract_check.csv` (Net Flows, Market Change, Ending AUM and Ending AUM LY for each tier and region, tolerance $0.01).

## Filter audit

### Page 1: Growth Drivers
| Level | Filter / interaction | Effect on numbers |
|---|---|---|
| Report | None | No effect |
| Page | None | No effect |
| Slicer | `dim_date[year]` = 2024 | Sets the year for every visual (intended) |
| Slicer | `dim_advisor[region]` = All (dropdown) | Shows all regions unless the viewer picks one (intended) |
| Visual | None | No effect |
| Edited interaction | Growth split column chart → tier bars and region bars: None | Clicking the column chart does not filter the bars, so no bar number changes silently |

### Page 2: Segment Detail
| Level | Filter / interaction | Effect on numbers |
|---|---|---|
| Drill-through | `dim_client[client_tier]` is the only drill-through field; Keep all filters = On | Shows only the chosen tier; year and slicers carry over (intended) |
| Visual | Top 10 table: Top N = 10 by Ending AUM | Limits the table only; cards are unaffected |
| Page / report | None | No effect |

**Confirmation:** No hidden filter changes any number silently. Checked by opening the Filters pane on both pages ("Filters on this page" and "Filters on all pages" are empty; see page1.png and page2.png) and by the reconciliation above, where all 43 Power BI values for 2024 match pandas.

## Notes

- The finished report is `dashboard/hw07.pbix` (21.9 MB, under GitHub's 100 MB limit).
- KPI numbers are shown in one-row table visuals instead of separate Card visuals. Same measures, same values. I tried Card (new) again in the second review, with AUM YoY % as the reference label, but in Apporto it rendered blank and froze Power BI, so the tables stay.
- Money values on page 1 all use $ format (Ending AUM, Net Flows, Market Change, and the bar labels). The bar charts show dark total labels at the end of each bar. The Net Flows column in the page 2 table shows 2 decimals.
- The Top 10 table shows `first_name` and `last_name` as two columns instead of a combined Client Name column.
- The Segment Detail trend line uses the date hierarchy, so it shows the month-by-month trend within the selected year. Its title is a measure (`Trend Insight Title`), for example "UHNW AUM climbed from $8.1bn to $9.6bn over 2024".
- AUM-Weighted Alpha is formatted as a percent (UHNW 2024 shows 1.41%).
- Accessibility: every visual has alt text. Charts and KPI tables use alt text measures (`Alt KPI Row`, `Alt Growth Split`, `Alt Tier Bars`, `Alt Region Bars`, `Alt Page2 Cards`, `Alt Segment Trend`, `Alt Top10 Table`), so a screen reader hears the current numbers. The slicers, the caveat text box and the back button have fixed alt text.
