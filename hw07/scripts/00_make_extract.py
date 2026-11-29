"""
HW7 Part A.5 - build data/growth_extract.csv with pandas (not from Power BI).

Reads the same Wildcat Capital Clean CSVs as the Assignment 6 script (they live in ../hw05/).

Grain: one row per year x client tier x region (5 years x 3 tiers x 5 regions = 75 rows).

Columns
  ending_aum     balance  AUM on the December snapshot of that year (snapshots fall on the 1st
                          of each month, so "December month-end" = the Dec 1 snapshot, which is
                          also what Ending AUM's LASTNONBLANK lands on)
  ending_aum_ly  balance  the same balance one year earlier (blank for the first year)
  net_flows      flow     Deposits - Withdrawals summed over the calendar year (same as [Net Flows])
  market_change  flow     ending_aum - ending_aum_ly - net_flows (blank for the first year)

Region follows the Power BI relationships exactly: each fact row gets the region of the advisor
on THAT fact row (fact_portfolio_snapshot[advisor_id] -> dim_advisor and
fact_transactions[advisor_id] -> dim_advisor). Client tier comes from dim_client via client_id.

Run from the hw07 folder:   python scripts/00_make_extract.py
"""

from pathlib import Path

import pandas as pd

HW07 = Path(__file__).resolve().parents[1]
DATA = HW07.parent / "hw05"            # the eight Wildcat Capital Clean CSVs (same as HW6)
OUT = HW07 / "data" / "growth_extract.csv"
KEYS = ["year", "client_tier", "region"]


def load():
    snap = pd.read_csv(DATA / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    txn = pd.read_csv(DATA / "fact_transactions.csv", parse_dates=["txn_date"])
    client = pd.read_csv(DATA / "dim_client.csv", dtype={"zip_code": str})
    advisor = pd.read_csv(DATA / "dim_advisor.csv")
    tier = client.set_index("client_id")["client_tier"]
    region = advisor.set_index("advisor_id")["region"]
    for df in (snap, txn):
        df["client_tier"] = df["client_id"].map(tier)
        df["region"] = df["advisor_id"].map(region)
        missing = df[["client_tier", "region"]].isna().any(axis=1).sum()
        if missing:
            raise ValueError(f"{missing} fact rows have no tier or region - check the keys")
    return snap, txn, sorted(client["client_tier"].dropna().unique()), sorted(advisor["region"].dropna().unique())


def build():
    snap, txn, tiers, regions = load()

    # Balance: December snapshot of each year (never summed across months)
    dec = snap[snap["snapshot_date"].dt.month == 12].copy()
    dec["year"] = dec["snapshot_date"].dt.year
    bal = dec.groupby(KEYS, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"})

    # Flow: Deposits - Withdrawals over the calendar year (every row, same as the DAX measure)
    t = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    t["signed"] = t["amount"].where(t["txn_type"] == "Deposit", -t["amount"])
    t["year"] = t["txn_date"].dt.year
    flo = t.groupby(KEYS, as_index=False)["signed"].sum().rename(columns={"signed": "net_flows"})

    # Full grid, so a combination with no activity still gets a row
    years = sorted(bal["year"].unique())
    dropped = sorted(set(flo["year"]) - set(years))
    if dropped:   # flows in a year with no December snapshot would silently fall out of the grid
        print(f"WARNING: net flows for {dropped} are not in the extract (no December snapshot).")
    grid = pd.MultiIndex.from_product([years, tiers, regions], names=KEYS).to_frame(index=False)
    out = grid.merge(bal, on=KEYS, how="left").merge(flo, on=KEYS, how="left")
    out[["ending_aum", "net_flows"]] = out[["ending_aum", "net_flows"]].fillna(0.0)

    # Prior-year balance for the same tier x region. First year stays blank (NaN), not 0.
    ly = out[KEYS + ["ending_aum"]].rename(columns={"ending_aum": "ending_aum_ly"})
    ly["year"] += 1
    out = out.merge(ly, on=KEYS, how="left")
    out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]

    out = out[KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
    return out.sort_values(KEYS).reset_index(drop=True)


def main():
    out = build()
    expected = out["year"].nunique() * out["client_tier"].nunique() * out["region"].nunique()
    if len(out) != expected:   # explicit check (an assert is skipped under python -O)
        raise ValueError(f"{len(out)} rows, expected {expected} (years x tiers x regions)")
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"Wrote {len(out)} rows to {OUT}")
    # Firm-level sanity check per year (balances summed across tier/region WITHIN a year only)
    print(out.groupby("year")[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
             .sum(min_count=1).round(2).to_string())


if __name__ == "__main__":
    main()
