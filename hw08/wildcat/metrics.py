"""KPI functions for the Wildcat Capital Insights app (the "DAX measures").

Plain Python only: no Streamlit code in this file, so pytest can test every
function without starting the app.

Business rules (same as ICE 13, Assignment 6 and Assignment 7):
- AUM is a BALANCE: take the last month in the selection, never add months.
- Flows and fees are FLOWS: add them up over the selection.
- Rates are recomputed from sums, never averaged.
- Net flows = Deposits - Withdrawals only.
- The first year in the data (2020) has no prior year: NaN, not zero.

Most functions take the monthly table from wildcat.data.build_monthly(),
already filtered by the page (year, tier, region, advisor).
"""

import math

import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds (same as the Power BI measure in Assignment 6):
ALPHA_OUTPERFORM = 0.02   # weighted alpha >= +2.0%  -> "Outperforming"
ALPHA_LAG = -0.02         # weighted alpha <= -2.0%  -> "Lagging", otherwise "In line"

# Advisor flag threshold: fee rate 3 bps or more away from the firm's rate
# (advisor rates sit within about +/-4 bps of the firm, so 3 bps flags the outliers).
FEE_GAP_FLAG_BPS = 3.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def last_month_rows(df, value_col="ending_aum"):
    """Rows of df in the last month that has AUM (the month a balance is read from)."""
    with_aum = df[df[value_col] > 0]
    if with_aum.empty:
        return with_aum
    return with_aum[with_aum["month"] == with_aum["month"].max()]


def pct_change(current, previous):
    """(current - previous) / |previous|; NaN when there is no previous value."""
    if previous is None or pd.isna(previous) or previous == 0 or pd.isna(current):
        return NAN
    return (current - previous) / abs(previous)


# ---------------------------------------------------------------------------
# Balances (last month only)
# ---------------------------------------------------------------------------
def ending_aum(df):
    """AUM summed over the last month in df that has AUM; a balance, never summed across months."""
    return float(last_month_rows(df)["ending_aum"].sum())


def ending_clients(df):
    """Number of clients in the last month in df that has AUM."""
    return int(last_month_rows(df)["clients"].sum())


def avg_aum_per_client(df):
    """Ending AUM / Ending clients (NaN when there are no clients)."""
    n = ending_clients(df)
    return ending_aum(df) / n if n else NAN


def weighted_alpha(df):
    """AUM-weighted active alpha in the last month = sum(aum x alpha) / sum(aum), suspect returns excluded."""
    rows = last_month_rows(df)
    den = rows["alpha_den"].sum()
    return float(rows["alpha_num"].sum() / den) if den else NAN


def alpha_signal(alpha):
    """'Outperforming' if alpha >= +2%, 'Lagging' if alpha <= -2%, else 'In line' ('n/a' if missing)."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


# ---------------------------------------------------------------------------
# Flows (summed) and rates (recomputed from sums)
# ---------------------------------------------------------------------------
def total_fees(df):
    """Sum of fees charged."""
    return float(df["fees"].sum())


def net_flows(df):
    """Deposits minus withdrawals, summed (dividends, buys and sells are not flows)."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Annualized fee rate in bps = fees x 12 x 10,000 / fee basis (both summed)."""
    basis = df["fee_basis"].sum()
    return float(df["fees"].sum() * 12 * 10_000 / basis) if basis else NAN


def fee_yield_bps(df):
    """Fee yield in bps = fees x 12 x 10,000 / sum of monthly AUM (the Power BI Fee Yield measure)."""
    aum_sum = df["ending_aum"].sum()
    return float(df["fees"].sum() * 12 * 10_000 / aum_sum) if aum_sum else NAN


# ---------------------------------------------------------------------------
# Growth split (Assignment 7)
# ---------------------------------------------------------------------------
def growth_split(df, year):
    """Ending AUM, LY, YoY %, net flows, market change (= AUM change - net flows) and organic growth for year."""
    cur = df[df["year"] == year]
    prev = df[df["year"] == year - 1]
    aum_now = ending_aum(cur) if not cur.empty else NAN
    flows = net_flows(cur)
    aum_ly = ending_aum(prev) if not prev.empty else NAN
    if pd.isna(aum_ly) or aum_ly == 0:
        aum_ly = NAN  # first year in the data: there is no prior year
    return {
        "ending_aum": aum_now,
        "ending_aum_ly": aum_ly,
        "aum_yoy": pct_change(aum_now, aum_ly),
        "net_flows": flows,
        "aum_change": aum_now - aum_ly,              # NaN in the first year
        "market_change": (aum_now - aum_ly) - flows,  # NaN in the first year
        "organic_growth": flows / aum_ly if not pd.isna(aum_ly) else NAN,
    }


def growth_split_by(df, year, by):
    """growth_split for each value of `by` (client_tier or region), largest AUM change first."""
    rows = []
    for name in sorted(df.loc[df["year"] == year, by].dropna().unique()):
        split = growth_split(df[df[by] == name], year)
        rows.append({by: name, **split})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values("aum_change", ascending=False).reset_index(drop=True)


def aum_by_month(df):
    """Ending AUM per month for a trend line: added up within each month only."""
    out = df.groupby("month", as_index=False)["ending_aum"].sum()
    return out[out["ending_aum"] > 0].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Advisor scorecard (Advisor Explorer)
# ---------------------------------------------------------------------------
def advisor_scorecard(df_year):
    """One row per advisor: ending AUM, clients, fee rate (bps), gap vs. firm (bps) and a flag."""
    firm_rate = effective_fee_rate_bps(df_year)
    rows = []
    for (advisor_id, advisor, region), g in df_year.groupby(["advisor_id", "advisor", "region"]):
        rate = effective_fee_rate_bps(g)
        gap = rate - firm_rate
        if pd.isna(gap):
            flag = "n/a"
        elif gap <= -FEE_GAP_FLAG_BPS:
            flag = "Below firm"
        elif gap >= FEE_GAP_FLAG_BPS:
            flag = "Above firm"
        else:
            flag = "In line"
        rows.append({
            "advisor_id": advisor_id, "advisor": advisor, "region": region,
            "ending_aum": ending_aum(g), "clients": ending_clients(g),
            "fees": total_fees(g), "fee_rate_bps": rate, "gap_bps": gap, "flag": flag,
        })
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values("ending_aum", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Client-level views (input: rows from wildcat.data.client_snapshots())
# ---------------------------------------------------------------------------
def clients_at_last_month(snap):
    """Each client's row in the last month of the selection (the balance date), largest AUM first."""
    if snap.empty:
        return snap
    last = snap[snap["month"] == snap["month"].max()]
    return last.sort_values("aum", ascending=False).reset_index(drop=True)


def top_clients(snap, n=10):
    """The n clients with the most AUM in the last month of the selection."""
    return clients_at_last_month(snap).head(n).reset_index(drop=True)


def client_weighted_alpha(rows):
    """AUM-weighted alpha over client rows = sum(aum x alpha) / sum(aum), suspect returns excluded."""
    ok = rows[rows["is_return_suspect"] == 0]
    den = ok["aum"].sum()
    return float((ok["aum"] * ok["active_alpha_ytd"]).sum() / den) if den else NAN


def share_beating_benchmark(rows):
    """Share of clients (suspect returns excluded) whose return YTD beat their benchmark."""
    ok = rows[rows["is_return_suspect"] == 0]
    return float((ok["active_alpha_ytd"] > 0).mean()) if len(ok) else NAN


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------
def money(x):
    """Format dollars as $12.73B, $48.7M or $512K; negatives as -$1.2M; missing as n/a."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    if x >= 1e3:
        return f"{sign}${x / 1e3:,.0f}K"
    return f"{sign}${x:,.0f}"


def pct(x, decimals=1):
    """Format a ratio as a percent (0.196 -> 19.6%); missing as n/a."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:.{decimals}%}"


def bps(x):
    """Format basis points with one decimal (45.5 bps); missing as n/a."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:.1f} bps"

