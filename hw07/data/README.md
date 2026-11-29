# `growth_extract.csv`

Built by `scripts/00_make_extract.py` from the same Wildcat Capital Clean CSVs as Assignment 6 (`../hw05/`: `fact_portfolio_snapshot`, `fact_transactions`, `dim_client`, `dim_advisor`), not from Power BI.

**Grain:** one row per **year × client tier × region** (75 rows). Tiers: HNW, Retail, UHNW. Region is `dim_advisor[region]`, joined exactly as in the Power BI model: each snapshot or transaction row takes the region of the advisor on that row (`fact[advisor_id] → dim_advisor`).

| Column | Type | Meaning | Can it be added across years? |
|---|---|---|---|
| `year` | Key | Calendar year | — |
| `client_tier` | Key | `dim_client[client_tier]` | — |
| `region` | Key | `dim_advisor[region]` (the client's advisor's region) | — |
| `ending_aum` | **Balance** | AUM on the December snapshot of that year (snapshots are dated the 1st of each month, so this is the Dec 1 row, the same one `[Ending AUM]` uses) | **No.** It is a point-in-time snapshot. It can be added across tiers or regions *within the same year*, never across years. |
| `ending_aum_ly` | **Balance** | The same December balance one year earlier. Blank for the first year in the data | **No.** Same rule as `ending_aum`. |
| `net_flows` | **Flow** | Net new money summed over the calendar year (Deposits − Withdrawals, every row, same as the `Net Flows` measure) | Yes, flows add up across months, years, tiers and regions. |
| `market_change` | **Flow** | `ending_aum − ending_aum_ly − net_flows`. Blank for the first year. Includes market performance plus fees and any other cash effects, not just investment returns | Yes, within the rows where it is not blank. |

**Blank values:** the first year has no prior-year balance, so `ending_aum_ly` and `market_change` are blank (the row is kept so the grid stays at 75 rows). Blanks are *not* zeros.
