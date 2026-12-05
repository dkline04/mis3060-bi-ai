"""About: KPI definitions, data limitations, and the audited AI-assisted summary."""

import pandas as pd
import streamlit as st

ctx = st.session_state["ctx"]

st.title("About this app")
st.caption(ctx["caption"])
st.markdown(
    "Wildcat Capital Insights rebuilds my Assignment 7 Power BI report as a web app and adds "
    "advisor and client drill-downs. Every number comes from `wildcat/metrics.py`, which is tested "
    "against my verified Assignment 6 values (`tests/test_metrics.py`)."
)

# ---------------------------------------------------------------------------
# KPI definitions
# ---------------------------------------------------------------------------
st.header("KPI definitions")
definitions = pd.DataFrame([
    ("Ending AUM", "Balance", "AUM in the last month of the selection; never added across months", "ending_aum"),
    ("Ending AUM LY", "Balance", "Ending AUM for the same selection one year earlier", "growth_split"),
    ("AUM YoY %", "Rate", "(Ending AUM − Ending AUM LY) ÷ Ending AUM LY", "growth_split"),
    ("Net Flows", "Flow", "Deposits − Withdrawals, summed (dividends, buys, sells are not flows)", "net_flows"),
    ("Market Change", "Flow", "(Ending AUM − Ending AUM LY) − Net Flows", "growth_split"),
    ("Organic Growth", "Rate", "Net Flows ÷ Ending AUM LY", "growth_split"),
    ("Total Fees", "Flow", "Sum of fees charged", "total_fees"),
    ("Effective fee rate", "Rate", "Fees × 12 × 10,000 ÷ fee basis (both summed), in bps", "effective_fee_rate_bps"),
    ("Fee Yield", "Rate", "Fees × 12 × 10,000 ÷ sum of monthly AUM, in bps", "fee_yield_bps"),
    ("Ending clients", "Balance", "Clients in the last month of the selection", "ending_clients"),
    ("Weighted alpha", "Rate", "Σ(AUM × active alpha YTD) ÷ Σ AUM in the last month, suspect returns excluded", "weighted_alpha"),
    ("Alpha signal", "Label", "Outperforming if alpha ≥ +2%, Lagging if ≤ −2%, else In line", "alpha_signal"),
    ("Gap vs. firm", "Rate", "Advisor fee rate − firm fee rate; flagged when 3 bps or more", "advisor_scorecard"),
], columns=["KPI", "Type", "Definition", "Function in metrics.py"])
st.dataframe(definitions, hide_index=True, width="stretch",
             column_config={"Function in metrics.py": st.column_config.TextColumn(width="medium")})
st.caption("Rates are always recomputed from sums, never averaged. The first year in the data "
           "(2020) has no prior year, so YoY %, Market Change and Organic Growth show n/a.")

# ---------------------------------------------------------------------------
# Limitations
# ---------------------------------------------------------------------------
st.header("Data limitations")
st.markdown(
    """
- **Synthetic data.** Wildcat Capital is a fictional firm; the data is generated for teaching.
- **Market Change is not pure market performance.** It is whatever part of the AUM change net
  flows do not explain, so it also includes dividends, fees and other cash effects.
- **Suspect returns.** About 3% of client-month returns are flagged `is_return_suspect = 1`. They
  are left out of every alpha number; the Client Explorer can hide those clients.
- **Region** is the region of the client's advisor on each snapshot, as in the Power BI model.
- **Monthly data.** AUM is a month-start snapshot (the "December" balance is the Dec 1 snapshot),
  and the Client Explorer shows balances at the last month of the selected year.
- **Flow dates and balance dates don't line up.** The AUM change runs from Dec 1 of last year to
  Dec 1 of this year, but Net Flows add up deposits and withdrawals from Jan 1 to Dec 31. So
  flows after Dec 1 (1,149 transactions, about \\$4.6M, in 2024) are counted in Net Flows but not yet
  in the ending balance, and Market Change absorbs the difference. This matches the Power BI model.
- **Flows after a client left.** 516 deposits and withdrawals are dated after the client's last
  snapshot (`is_post_departure_txn = 1`). They add about \\$1.56M to 2023 net flows but never appear
  in AUM. They are kept so the numbers match Assignments 6 and 7.
"""
)

# ---------------------------------------------------------------------------
# Audited AI-assisted summary (static text: no live AI calls)
# ---------------------------------------------------------------------------
st.header("2024 summary for the managing director")
st.info("**AI-assisted and audited.** Drafted with Claude from my verified 2024 numbers, edited by me, "
        "and every number checked against the tests below. The text is fixed and always describes "
        "2024 for the whole firm, whatever the sidebar filters say.", icon="🤖")
st.markdown(
    """
In 2024, Wildcat Capital grew to **\\$12.73B** in assets under management, up **19.6%** from
\\$10.64B a year earlier. Almost all of that \\$2.08B increase came from the markets, not from new
money: Market Change added **\\$2.01B**, while clients brought in only **\\$77.5M** of new client money,
an organic growth rate of **0.73%**. UHNW clients drove most of the growth, but Retail is the one
tier where new money matters: its **\\$44.2M** of net flows was more than half of its \\$85.7M
increase. The Northeast and Mid-Atlantic added the most dollars, yet every region grew between
**19% and 21%**. The firm earned **\\$48.7M** in fees at an effective rate of **45.5 bps**, and
portfolios beat their benchmarks by **1.45%** on an AUM-weighted basis. Keep in mind that Market Change
also includes dividends, fees and timing differences, so it is not pure investment performance.
"""
)

st.subheader("Audit table")
audit = pd.DataFrame([
    ("$12.73B ending AUM; $10.64B a year earlier; up 19.6%", "ending_aum, growth_split", "test_2024_firm_kpis, test_2024_growth_split"),
    ("$2.08B increase; $2.01B Market Change", "growth_split", "test_2024_growth_split"),
    ("$77.5M net new money; 0.73% organic growth", "net_flows, growth_split", "test_2024_firm_kpis, test_2024_growth_split"),
    ("UHNW drove most of the growth", "growth_split_by('client_tier')", "test_2024_tier_split"),
    ("Retail $44.2M net flows, more than half of its $85.7M increase", "growth_split_by('client_tier')", "test_2024_tier_split"),
    ("Northeast and Mid-Atlantic added the most; regions grew 19% to 21%", "growth_split_by('region')", "test_2024_region_split"),
    ("$48.7M fees at 45.5 bps", "total_fees, effective_fee_rate_bps", "test_2024_firm_kpis"),
    ("Beat benchmarks by 1.45% (AUM-weighted)", "weighted_alpha", "test_weighted_alpha_excludes_suspect_returns"),
    ("Market Change includes dividends and fees", "growth_split (definition)", "Limitation; same caveat as Assignment 7"),
], columns=["Number or claim", "Metric function", "Test (tests/test_metrics.py)"])
st.dataframe(audit, hide_index=True, width="stretch")
