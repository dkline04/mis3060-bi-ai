"""
HW7 Part D - reconcile the 2024 dashboard numbers (extends HW6 scripts/01_reconcile_measures.py).

1. Recomputes every number to reconcile in pandas straight from the Wildcat Capital Clean CSVs
   (../hw05/). Nothing is read from Power BI for this step. Writes reports/pandas_values.csv.
2. Writes dashboard/powerbi_values_export.dax: the DAX query that exports the same rows from
   Power BI (run it in DAX query view, Copy > Entire table, save as reports/powerbi_values.csv
   with columns measure, slice, value - the same format as HW6).
3. Writes reports/kpi_reconciliation.csv:
   measure, slice, powerbi_value, pandas_value, abs_diff, match
   Same tolerance as HW6: 0.01 for currency, 0.0001 for ratios plus a relative check of 1e-6,
   counts exact, text exact. No 2024 row may be blank.
4. Extract check: the 2024 rows of data/growth_extract.csv, summed to tier and to region, must
   match the Tier and Region rows here. Writes reports/extract_check.csv.

Rows reconciled (all 2024):
  * Page 1 cards, firm level ("Year 2024"): Ending AUM, Ending AUM LY, AUM YoY %, Net Flows,
    Market Change, Organic Growth Rate
  * Net Flows / Market Change split for each tier ("2024 HNW") and each region
    ("2024 Region <name>"), plus Ending AUM and Ending AUM LY so the split can be checked
  * Page 2 cards for PAGE2_TIER: Ending AUM, Ending Clients, Avg AUM per Client,
    Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal

Region follows the model's relationships: each fact row takes the region of the advisor on that
row (fact[advisor_id] -> dim_advisor[region]).

Run from the hw07 folder:   python scripts/01_reconcile_kpis.py
Exit code 0 when every row matches and the extract check passes, 1 otherwise.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW07 = Path(__file__).resolve().parents[1]
DATA = HW07.parent / "hw05"
REPORTS = HW07 / "reports"
EXTRACT = HW07 / "data" / "growth_extract.csv"
DAX_OUT = HW07 / "dashboard" / "powerbi_values_export.dax"
YEAR = 2024
PAGE2_TIER = "UHNW"                    # the tier whose Page 2 cards you reconcile (your choice)

# ------------------------------------------------------------------ load the clean CSVs
snap = pd.read_csv(DATA / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA / "fact_fees.csv", parse_dates=["fee_date"])
txn = pd.read_csv(DATA / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA / "dim_client.csv", dtype={"zip_code": str})
advisor = pd.read_csv(DATA / "dim_advisor.csv")
dim_date = pd.read_csv(DATA / "dim_date.csv", parse_dates=["date"])

tier_of = client.set_index("client_id")["client_tier"]
region_of = advisor.set_index("advisor_id")["region"]
for df in (snap, fees, txn):
    df["client_tier"] = df["client_id"].map(tier_of)   # fact -> dim_client
    df["region"] = df["advisor_id"].map(region_of)     # fact -> dim_advisor
    unmapped = df[["client_tier", "region"]].isna().any(axis=1).sum()
    if unmapped:   # same check as 00_make_extract.py: an unmatched key would drop out of tier/region rows
        sys.exit(f"{unmapped} fact rows have no tier or region - check the keys")

DATE_MIN, DATE_MAX = dim_date["date"].min(), dim_date["date"].max()
TIERS = sorted(client["client_tier"].dropna().unique())
REGIONS = sorted(advisor["region"].dropna().unique())
if PAGE2_TIER not in TIERS:
    sys.exit(f"PAGE2_TIER '{PAGE2_TIER}' is not one of {TIERS}")


# A group filter is None (firm), ("tier", name) or ("region", name).
def in_slice(df, col, start, end, grp=None):
    m = (df[col] >= start) & (df[col] <= end)
    if grp is not None:
        kind, val = grp
        m &= df["client_tier" if kind == "tier" else "region"] == val
    return df[m]


def shift_year(start, end):
    """SAMEPERIODLASTYEAR, clipped to the date table."""
    s, e = start - pd.DateOffset(years=1), end - pd.DateOffset(years=1)
    return None if e < DATE_MIN else (max(s, DATE_MIN), min(e, DATE_MAX))


# ------------------------------------------------------------------ measure definitions (= ICE12/HW6 DAX)
def last_rows(start, end, g=None):
    rows = in_slice(snap, "snapshot_date", start, end, g)
    return rows if rows.empty else rows[rows["snapshot_date"] == rows["snapshot_date"].max()]


def ending_aum(s, e, g=None):
    r = last_rows(s, e, g)
    return r["aum"].sum() if not r.empty else np.nan


def ending_clients(s, e, g=None):
    r = last_rows(s, e, g)
    return r["client_id"].nunique() if not r.empty else np.nan


def avg_aum_per_client(s, e, g=None):
    return ending_aum(s, e, g) / ending_clients(s, e, g)


def ending_aum_ly(s, e, g=None):
    w = shift_year(s, e)
    return ending_aum(*w, g) if w else np.nan


def aum_yoy(s, e, g=None):
    ly = ending_aum_ly(s, e, g)
    return (ending_aum(s, e, g) - ly) / ly


def net_flows(s, e, g=None):
    r = in_slice(txn, "txn_date", s, e, g)
    return (r.loc[r["txn_type"] == "Deposit", "amount"].sum()
            - r.loc[r["txn_type"] == "Withdrawal", "amount"].sum())


def market_change(s, e, g=None):          # NEW in HW7
    return (ending_aum(s, e, g) - ending_aum_ly(s, e, g)) - net_flows(s, e, g)


def organic_growth(s, e, g=None):
    return net_flows(s, e, g) / ending_aum_ly(s, e, g)


def fee_yield_bps(s, e, g=None):
    naive = in_slice(snap, "snapshot_date", s, e, g)["aum"].sum()
    return in_slice(fees, "fee_date", s, e, g)["amount"].sum() * 12 * 10_000 / naive


def weighted_alpha(s, e, g=None):
    r = last_rows(s, e, g)
    r = r[r["is_return_suspect"] == 0]
    return (r["active_alpha_ytd"] * r["aum"]).sum() / r["aum"].sum()


def alpha_signal(s, e, g=None):
    a = weighted_alpha(s, e, g)
    if pd.isna(a):
        return ""
    return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


MEASURES = {
    "Ending AUM": (ending_aum, "currency"),
    "Ending AUM LY": (ending_aum_ly, "currency"),
    "AUM YoY %": (aum_yoy, "ratio"),
    "Net Flows": (net_flows, "currency"),
    "Market Change": (market_change, "currency"),
    "Organic Growth Rate": (organic_growth, "ratio"),
    "Ending Clients": (ending_clients, "count"),
    "Avg AUM per Client": (avg_aum_per_client, "currency"),
    "Fee Yield (bps)": (fee_yield_bps, "ratio"),
    "AUM-Weighted Alpha": (weighted_alpha, "ratio"),
    "Alpha Signal": (alpha_signal, "text"),
}


# ------------------------------------------------------------------ slices
def build_slices():
    """(measure, slice label, group) - every slice is calendar year 2024."""
    out = []
    for m in ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change",
              "Organic Growth Rate"]:
        out.append((m, f"Year {YEAR}", None))
    split = ["Net Flows", "Market Change", "Ending AUM", "Ending AUM LY"]
    for t in TIERS:
        out += [(m, f"{YEAR} {t}", ("tier", t)) for m in split]
    for r in REGIONS:
        out += [(m, f"{YEAR} Region {r}", ("region", r)) for m in split]
    for m in ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
              "AUM-Weighted Alpha", "Alpha Signal"]:
        row = (m, f"{YEAR} {PAGE2_TIER}", ("tier", PAGE2_TIER))
        if row not in out:
            out.append(row)
    return out


def build_pandas():
    s, e = pd.Timestamp(f"{YEAR}-01-01"), pd.Timestamp(f"{YEAR}-12-31")
    rows = []
    for m, label, g in build_slices():
        fn, kind = MEASURES[m]
        rows.append({"measure": m, "slice": label, "pandas_value": fn(s, e, g), "kind": kind})
    return pd.DataFrame(rows)


def write_dax_export():
    """The DAX query that exports exactly these rows from Power BI (same layout as HW6)."""
    lines = []
    for m, label, g in build_slices():
        filt = f"dim_date[year] = {YEAR}"
        if g and g[0] == "tier":
            filt += f', dim_client[client_tier] = "{g[1]}"'
        elif g:
            filt += f', dim_advisor[region] = "{g[1]}"'
        if MEASURES[m][1] == "text":
            val = f"CALCULATE ( [{m}], {filt} )"
        else:
            val = (f'VAR v = CALCULATE ( [{m}], {filt} ) RETURN IF ( ISBLANK ( v ), "", '
                   f'FORMAT ( v, "0.000000000000" ) )')
        lines.append(f'ROW ( "measure", "{m}", "slice", "{label}", "value", {val} )')
    DAX_OUT.parent.mkdir(exist_ok=True)
    DAX_OUT.write_text("// HW7 export for reports/powerbi_values.csv - written by "
                       "scripts/01_reconcile_kpis.py\n// Run in DAX query view, then Copy > "
                       "Entire table, save as CSV with columns measure, slice, value\n"
                       "EVALUATE\nUNION (\n" + ",\n".join(lines) + "\n)\n", encoding="utf-8")


def values_match(pv, qv, kind):
    """HW6 tolerance: 0.01 currency, 0.0001 ratio plus 1e-6 relative, counts exact."""
    diff = abs(pv - qv)
    if kind == "count":
        return diff, diff == 0
    if kind == "currency":
        return diff, diff <= 0.01
    return diff, diff <= 0.0001 and math.isclose(pv, qv, rel_tol=1e-6, abs_tol=1e-12)


# ------------------------------------------------------------------ extract check
def extract_check(pandas_df):
    """2024 extract rows summed to tier / region vs. the Tier / Region rows above."""
    ex = pd.read_csv(EXTRACT)
    ex = ex[ex["year"] == YEAR]
    cols = {"Net Flows": "net_flows", "Market Change": "market_change",
            "Ending AUM": "ending_aum", "Ending AUM LY": "ending_aum_ly"}
    look = pandas_df.set_index(["measure", "slice"])["pandas_value"]
    rows = []
    for by, label in [("client_tier", "{}"), ("region", "Region {}")]:
        sums = ex.groupby(by)[list(cols.values())].sum()
        for seg, r in sums.iterrows():
            for m, c in cols.items():
                key = (m, f"{YEAR} " + label.format(seg))
                pv = look.get(key, np.nan)
                diff = abs(r[c] - pv)
                rows.append([*key, r[c], pv, diff, bool(diff <= 0.01)])
    chk = pd.DataFrame(rows, columns=["measure", "slice", "extract_value", "pandas_value",
                                      "abs_diff", "match"])
    chk.to_csv(REPORTS / "extract_check.csv", index=False)
    n_bad = int((~chk["match"]).sum())
    print(f"Extract check: {len(chk)} rows compared, {len(chk) - n_bad} match, {n_bad} do not.")
    if n_bad:
        print(chk[~chk["match"]].to_string(index=False))
    return n_bad == 0


# ------------------------------------------------------------------ main
def main():
    REPORTS.mkdir(exist_ok=True)
    pandas_df = build_pandas()
    pandas_df.drop(columns="kind").to_csv(REPORTS / "pandas_values.csv", index=False)
    write_dax_export()
    extract_ok = extract_check(pandas_df) if EXTRACT.exists() else False
    if not EXTRACT.exists():
        print("No data/growth_extract.csv - run scripts/00_make_extract.py first.")

    pbi_path = REPORTS / "powerbi_values.csv"
    if not pbi_path.exists():
        print(f"No {pbi_path.name} yet. Wrote pandas_values.csv ({len(pandas_df)} rows) and "
              f"{DAX_OUT.name}; run that query in Power BI to create {pbi_path.name}.")
        return 1

    pbi = pd.read_csv(pbi_path, keep_default_na=False).rename(columns={"value": "powerbi_value"})
    problems = []
    dups = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if not dups.empty:
        problems.append(f"{len(dups)} duplicate (measure, slice) rows in {pbi_path.name}")
    merged = pandas_df.merge(pbi, on=["measure", "slice"], how="outer", indicator=True)
    extra = merged[merged["_merge"] == "right_only"]
    if not extra.empty:
        problems.append(f"{len(extra)} rows in {pbi_path.name} that the script does not compute: "
                        + ", ".join(extra["measure"] + " / " + extra["slice"]))

    out = []
    for _, r in merged[merged["_merge"] != "right_only"].iterrows():
        pv, qv, kind, key = r["powerbi_value"], r["pandas_value"], r["kind"], (r["measure"], r["slice"])
        if r["_merge"] == "left_only":
            out.append([*key, "", qv, "", False])
        elif kind == "text":
            out.append([*key, pv, qv, "", str(pv) == str(qv) and pv != ""])
        elif str(pv).strip() == "" or pd.isna(qv):          # no 2024 row may be blank
            out.append([*key, pv, "" if pd.isna(qv) else qv, "", False])
        else:
            diff, ok = values_match(float(pv), float(qv), kind)
            out.append([*key, float(pv), qv, diff, ok])

    rec = pd.DataFrame(out, columns=["measure", "slice", "powerbi_value", "pandas_value",
                                     "abs_diff", "match"])
    rec.to_csv(REPORTS / "kpi_reconciliation.csv", index=False)
    n_bad = int((~rec["match"]).sum())
    print(f"{len(rec)} rows compared, {len(rec) - n_bad} match, {n_bad} do not.")
    if n_bad:
        print(rec[~rec["match"]].to_string(index=False))
    for p in problems:
        print("PROBLEM:", p)
    return 1 if (n_bad or problems or not extract_ok) else 0


if __name__ == "__main__":
    sys.exit(main())
