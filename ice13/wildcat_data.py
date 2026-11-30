"""Data layer for the Wildcat Capital KPI app.

This file is the "data model + DAX measures" of the Streamlit app:
- load_tables()   reads the CSVs (like Get Data / Power Query)
- build_monthly() combines them into one small monthly table (like the model)
- ending_aum(), total_fees(), net_flows(), effective_fee_rate_bps()
  are the KPIs (like DAX measures). Each takes an already-filtered
  monthly table and returns one number.

app.py never reads a CSV itself; it only calls these functions.
"""

from pathlib import Path

import numpy as np
import pandas as pd

# The data folder sits next to this file: ice13/data/wildcat.
# Built from this file's location, so it works on any computer.
DATA_DIR = Path(__file__).resolve().parent / "data" / "wildcat"

KEYS = ["month", "client_tier", "advisor_id"]


# ---------------------------------------------------------------------------
# 1. Read the data
# ---------------------------------------------------------------------------
def load_tables():
    """Read the five CSVs we need and return them in a dictionary."""
    tables = {
        "dim_client": pd.read_csv(DATA_DIR / "dim_client.csv"),
        "dim_advisor": pd.read_csv(DATA_DIR / "dim_advisor.csv"),
        "fact_portfolio_snapshot": pd.read_csv(
            DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"]
        ),
        "fact_fees": pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"]),
        "fact_transactions": pd.read_csv(
            DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"]
        ),
    }
    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


# ---------------------------------------------------------------------------
# 2. Combine it once: one row per month x client tier x advisor
# ---------------------------------------------------------------------------
def build_monthly(tables):
    """Return the monthly table (one row per month x client_tier x advisor_id)."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: AUM and client count per month, tier and advisor.
    #    Adding AUM across clients WITHIN one month is correct.
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    aum = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"), clients=("client_id", "nunique")
    )

    # b. Fees: fees charged and the AUM they were charged on.
    fees = tables["fact_fees"].merge(tiers, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_sums = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"), fee_basis=("aum_basis", "sum")
    )

    # c. Transactions: only deposits (+) and withdrawals (-).
    #    Daily dates are moved back to the 1st of their month so they
    #    line up with the other two tables.
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].merge(
        tiers, on="client_id", how="left"
    )
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = np.where(
        txn["txn_type"] == "Deposit", txn["amount"], -txn["amount"]
    )
    flows = txn.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    # d. Put the three together, keeping rows that appear in any of them,
    #    then add the advisor's name and region and the year.
    monthly = aum.merge(fee_sums, on=KEYS, how="outer").merge(flows, on=KEYS, how="outer")
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)
    monthly = monthly.merge(
        tables["dim_advisor"][["advisor_id", "advisor", "region"]], on="advisor_id", how="left"
    )
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 3. KPIs (one function per Power BI measure)
# ---------------------------------------------------------------------------
def ending_aum(df):
    """AUM in the LAST month of df that has AUM. A balance: never add across months."""
    with_aum = df[df["ending_aum"] > 0]
    if with_aum.empty:
        return 0.0
    last_month = with_aum["month"].max()
    return float(with_aum.loc[with_aum["month"] == last_month, "ending_aum"].sum())


def total_fees(df):
    """Sum of fees."""
    return float(df["fees"].sum())


def net_flows(df):
    """Deposits minus withdrawals."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Annualized fee rate in basis points, recomputed from sums (never averaged)."""
    basis = df["fee_basis"].sum()
    if basis == 0:
        return float("nan")
    return float(df["fees"].sum() * 12 * 10_000 / basis)


def ending_aum_by_month(df):
    """AUM per month for the trend chart: added up within each month only."""
    return df.groupby("month", as_index=False)["ending_aum"].sum()


def fees_by_tier(df):
    """Total fees per client tier, largest first."""
    return (
        df.groupby("client_tier", as_index=False)["fees"].sum()
        .sort_values("fees", ascending=False)
        .reset_index(drop=True)
    )


def top_advisors(df, n=10):
    """The n advisors with the most fees, with region and fee rate (from sums)."""
    grouped = df.groupby(["advisor", "region"], as_index=False)[["fees", "fee_basis"]].sum()
    grouped["fee_rate_bps"] = np.where(
        grouped["fee_basis"] > 0, grouped["fees"] * 12 * 10_000 / grouped["fee_basis"], np.nan
    )
    top = grouped.sort_values("fees", ascending=False).head(n).reset_index(drop=True)
    return top[["advisor", "region", "fees", "fee_rate_bps"]]


def pct_change(current, previous):
    """% change vs the previous value; None when there is nothing to compare with."""
    if previous is None or previous == 0 or pd.isna(previous):
        return None
    return (current - previous) / abs(previous)


def money(x):
    """Format a number as $12.73B, $48.7M or $512K."""
    if x is None or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:,.0f}K"


# ---------------------------------------------------------------------------
# 4. Growth drivers (the measures behind the Power BI "Growth Drivers" page)
# ---------------------------------------------------------------------------
def market_change(df_year, df_prev):
    """AUM change not explained by net new money: AUM change minus net flows."""
    return ending_aum(df_year) - ending_aum(df_prev) - net_flows(df_year)


def organic_growth_rate(df_year, df_prev):
    """Net flows as a share of AUM at the start of the year (prior year's ending AUM)."""
    start = ending_aum(df_prev)
    if start == 0:
        return float("nan")
    return net_flows(df_year) / start


def growth_split(df_year, df_prev, by):
    """For each tier or region: AUM change, split into net flows and market change.

    Each group's AUM still uses only its last month (ending_aum), never a sum
    across months.
    """
    rows = []
    for name in sorted(df_year[by].unique()):
        cur = df_year[df_year[by] == name]
        prev = df_prev[df_prev[by] == name]
        change = ending_aum(cur) - ending_aum(prev)
        flows = net_flows(cur)
        rows.append({by: name, "aum_change": change, "net_flows": flows,
                     "market_change": change - flows})
    return pd.DataFrame(rows).sort_values("aum_change", ascending=False).reset_index(drop=True)
