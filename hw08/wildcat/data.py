"""Data layer for the Wildcat Capital Insights app (no Streamlit code here).

This is the "Get Data + model" step, the same job Power Query and the star
schema did in Power BI:
- load_tables()       reads the six CSVs
- build_monthly()     one row per month x client tier x advisor (4,500 rows),
                      used by the Growth Overview and Advisor Explorer pages
- client_snapshots()  one row per client per month, used by the Client Explorer
                      and the advisor top 10 clients

streamlit_app.py calls these once through @st.cache_data, so the pages never
re-read the raw CSVs.
"""

from pathlib import Path

import numpy as np
import pandas as pd

# This file sits in hw08/wildcat/, so the data folder is one level UP:
# hw08/data/wildcat. Built from this file's location, so it works on any
# computer and on Streamlit Community Cloud.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

KEYS = ["month", "client_tier", "advisor_id"]


# ---------------------------------------------------------------------------
# 1. Read the data
# ---------------------------------------------------------------------------
def load_tables():
    """Read the six CSVs the app uses and return them in a dictionary."""
    tables = {
        "dim_client": pd.read_csv(DATA_DIR / "dim_client.csv"),
        "dim_advisor": pd.read_csv(DATA_DIR / "dim_advisor.csv"),
        "dim_benchmark": pd.read_csv(DATA_DIR / "dim_benchmark.csv"),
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
    clients = tables["dim_client"]
    clients["client"] = clients["first_name"] + " " + clients["last_name"]
    return tables


# ---------------------------------------------------------------------------
# 2. The monthly table: one row per month x client tier x advisor
# ---------------------------------------------------------------------------
def build_monthly(tables):
    """Return the monthly table (month x client_tier x advisor_id, 4,500 rows) with alpha parts."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: AUM and client count per month, tier and advisor.
    #    Adding AUM across clients WITHIN one month is correct.
    #    Alpha parts count only rows whose return is NOT suspect
    #    (is_return_suspect = 0), as in the Power BI measure.
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    ok = snap["is_return_suspect"] == 0
    snap["alpha_num"] = np.where(ok, snap["aum"] * snap["active_alpha_ytd"], 0.0)
    snap["alpha_den"] = np.where(ok, snap["aum"], 0.0)
    aum = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # b. Fees: fees charged and the AUM they were charged on.
    fees = tables["fact_fees"].merge(tiers, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_sums = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"), fee_basis=("aum_basis", "sum")
    )

    # c. Transactions: only deposits (+) and withdrawals (-).
    #    Daily dates move back to the 1st of their month to line up with the
    #    other two tables.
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
    number_cols = [
        "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den",
    ]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)
    monthly = monthly.merge(
        tables["dim_advisor"][["advisor_id", "advisor", "region"]], on="advisor_id", how="left"
    )
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 3. Client snapshots: one row per client per month
# ---------------------------------------------------------------------------
def client_snapshots(tables):
    """Return client-month rows with client name, tier, risk profile, advisor, region and benchmark."""
    client_cols = ["client_id", "client", "client_tier", "risk_profile"]
    snap = tables["fact_portfolio_snapshot"].merge(
        tables["dim_client"][client_cols], on="client_id", how="left"
    )
    # Region = region of the advisor on the snapshot row (same relationship as Power BI).
    snap = snap.merge(
        tables["dim_advisor"][["advisor_id", "advisor", "region"]], on="advisor_id", how="left"
    )
    snap = snap.merge(
        tables["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"}),
        on="benchmark_id", how="left",
    )
    snap["month"] = snap["snapshot_date"]
    snap["year"] = snap["month"].dt.year
    columns = [
        "month", "year", "client_id", "client", "client_tier", "risk_profile",
        "advisor_id", "advisor", "region", "benchmark", "aum", "return_ytd",
        "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
    ]
    return snap[columns].sort_values(["client_id", "month"]).reset_index(drop=True)
