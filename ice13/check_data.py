"""Quick check of the data layer. Run with:  python check_data.py"""

import pandas as pd

import wildcat_data as wd

# Show all columns when printing tables
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

tables = wd.load_tables()
monthly = wd.build_monthly(tables)

# (1) size of the table
print("1. Rows, columns:", monthly.shape)
# (2) column names
print("2. Columns:", list(monthly.columns))
# (3) first five rows
print("3. First five rows:")
print(monthly.head())
# (4) first and last month
print("4. First month:", monthly["month"].min().date(), "| Last month:", monthly["month"].max().date())
# (5) rows that repeat the same month + tier + advisor (should be 0)
print("5. Duplicate month x tier x advisor rows:", int(monthly.duplicated(wd.KEYS).sum()))
# (6) empty (missing) values (should be 0)
print("6. Missing values:", int(monthly.isna().sum().sum()))

# 2024 KPIs, all tiers and regions (Checkpoint 2b)
y2024 = monthly[monthly["year"] == 2024]
print()
print("2024 KPIs (all tiers, all regions)")
print("  Ending AUM:        ", wd.money(wd.ending_aum(y2024)))
print("  Total fees:        ", wd.money(wd.total_fees(y2024)))
print("  Net flows:         ", wd.money(wd.net_flows(y2024)))
print(f"  Effective fee rate: {wd.effective_fee_rate_bps(y2024):.1f} bps")
