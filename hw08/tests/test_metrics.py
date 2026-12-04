"""Tests for wildcat/metrics.py. Run from the hw08/ folder with:  pytest -q

Every expected value comes from my Assignment 6 verified values
(hw06/reports/pandas_values.csv, all reconciled to Power BI), which are also
the numbers behind my Assignment 7 report. The tests call the metrics module
only, never the app.
"""

import math

import pandas as pd
import pytest

from wildcat import data, metrics

CENT = 0.01      # tolerance for dollar amounts (same as Assignment 6)
RATE = 1e-6      # tolerance for ratios
BPS = 1e-6       # tolerance for basis points


@pytest.fixture(scope="module")
def monthly():
    return data.build_monthly(data.load_tables())


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


# ---------------------------------------------------------------------------
# The monthly table itself
# ---------------------------------------------------------------------------
def test_monthly_table_shape(monthly):
    """4,500 rows (60 months x 3 tiers x 25 advisors), no duplicates, no missing values."""
    assert len(monthly) == 4_500
    assert not monthly.duplicated(data.KEYS).any()
    assert monthly.isna().sum().sum() == 0


# ---------------------------------------------------------------------------
# 1. 2024 firm-level KPIs (ICE 13 Checkpoint 2b)
# ---------------------------------------------------------------------------
def test_2024_firm_kpis(y2024):
    assert metrics.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert metrics.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)
    assert metrics.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)
    assert metrics.effective_fee_rate_bps(y2024) == pytest.approx(45.5323, abs=1e-4)
    assert metrics.ending_clients(y2024) == 2_325
    assert metrics.fee_yield_bps(y2024) == pytest.approx(43.154344109040835, abs=BPS)


# ---------------------------------------------------------------------------
# 2. 2024 growth split (Assignment 7 Page 1 cards)
# ---------------------------------------------------------------------------
def test_2024_growth_split(monthly):
    g = metrics.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert g["aum_yoy"] == pytest.approx(0.19582957976434134, abs=RATE)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.007281659094554338, abs=RATE)
    # The split must add back up to the AUM change.
    assert g["net_flows"] + g["market_change"] == pytest.approx(
        g["ending_aum"] - g["ending_aum_ly"], abs=CENT
    )


# ---------------------------------------------------------------------------
# 3. One segment: UHNW in 2024 (Assignment 7 Page 2 drill-through cards)
# ---------------------------------------------------------------------------
def test_2024_uhnw_segment(monthly):
    uhnw = monthly[monthly["client_tier"] == "UHNW"]
    u24 = uhnw[uhnw["year"] == 2024]
    assert metrics.ending_aum(u24) == pytest.approx(9_647_598_426.64, abs=CENT)
    assert metrics.ending_clients(u24) == 244
    assert metrics.avg_aum_per_client(u24) == pytest.approx(39_539_337.81, abs=CENT)
    assert metrics.fee_yield_bps(u24) == pytest.approx(36.14221284927203, abs=BPS)
    assert metrics.weighted_alpha(u24) == pytest.approx(0.014096625252727847, abs=RATE)
    assert metrics.alpha_signal(metrics.weighted_alpha(u24)) == "In line"
    g = metrics.growth_split(uhnw, 2024)
    assert g["net_flows"] == pytest.approx(8_101_601.39, abs=CENT)
    assert g["market_change"] == pytest.approx(1_572_474_887.34, abs=CENT)


def test_2024_tier_split(monthly):
    by_tier = metrics.growth_split_by(monthly, 2024, "client_tier").set_index("client_tier")
    assert by_tier.index[0] == "UHNW"                       # UHNW drove most of the growth
    assert by_tier.loc["UHNW", "aum_change"] / by_tier["aum_change"].sum() > 0.75
    assert by_tier["net_flows"].idxmax() == "Retail"        # Retail brought the most new money
    assert by_tier.loc["Retail", "net_flows"] == pytest.approx(44_184_047.61, abs=CENT)
    assert by_tier.loc["Retail", "aum_change"] == pytest.approx(85_656_849.22, abs=CENT)
    assert by_tier.loc["Retail", "net_flows"] / by_tier.loc["Retail", "aum_change"] > 0.5


def test_2024_region_split(monthly):
    by_region = metrics.growth_split_by(monthly, 2024, "region").set_index("region")
    assert list(by_region.index[:2]) == ["Northeast", "Mid-Atlantic"]  # sorted, largest first
    assert by_region.loc["Northeast", "ending_aum"] == pytest.approx(4_530_738_631.38, abs=CENT)
    assert by_region.loc["Northeast", "net_flows"] == pytest.approx(32_200_393.44, abs=CENT)
    assert by_region.loc["Northeast", "market_change"] == pytest.approx(703_081_496.10, abs=CENT)
    # Regions add back up to the firm (flows add across regions within a year).
    firm = metrics.growth_split(monthly, 2024)
    assert by_region["market_change"].sum() == pytest.approx(firm["market_change"], abs=CENT)
    # "Every region grew between 19% and 21%"
    assert by_region["aum_yoy"].min() > 0.19 and by_region["aum_yoy"].max() < 0.21


# ---------------------------------------------------------------------------
# 4. TRAP: Ending AUM is NOT the sum of monthly AUM
# ---------------------------------------------------------------------------
def test_trap_ending_aum_is_not_sum_of_months(y2024):
    naive_sum = y2024["ending_aum"].sum()            # Power BI "AUM (naive SUM)"
    assert naive_sum == pytest.approx(135_459_843_783.73, abs=CENT)
    assert metrics.ending_aum(y2024) != pytest.approx(naive_sum)
    assert metrics.ending_aum(y2024) < naive_sum / 10  # ~$12.7B, not ~$135.5B
    # It is the December balance only.
    dec = y2024[y2024["month"] == pd.Timestamp("2024-12-01")]
    assert metrics.ending_aum(y2024) == pytest.approx(dec["ending_aum"].sum(), abs=CENT)


# ---------------------------------------------------------------------------
# 5. First year: 2020 has no prior year (NaN, not zero)
# ---------------------------------------------------------------------------
def test_first_year_has_no_prior_year(monthly):
    g = metrics.growth_split(monthly, 2020)
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)
    for key in ["ending_aum_ly", "aum_yoy", "aum_change", "market_change", "organic_growth"]:
        assert math.isnan(g[key]), f"{key} should be NaN in 2020, got {g[key]}"
    assert metrics.money(g["market_change"]) == "n/a"


# ---------------------------------------------------------------------------
# Alpha: suspect returns are excluded
# ---------------------------------------------------------------------------
def test_weighted_alpha_excludes_suspect_returns(y2024):
    assert metrics.weighted_alpha(y2024) == pytest.approx(0.01447994680056427, abs=RATE)
    # The alpha weights are smaller than total AUM because suspect rows are left out.
    last = metrics.last_month_rows(y2024)
    assert last["alpha_den"].sum() < last["ending_aum"].sum()


@pytest.mark.parametrize(
    "alpha, signal",
    [(0.025, "Outperforming"), (0.02, "Outperforming"), (0.0, "In line"),
     (-0.02, "Lagging"), (float("nan"), "n/a")],
)
def test_alpha_signal_thresholds(alpha, signal):
    assert metrics.alpha_signal(alpha) == signal


# ---------------------------------------------------------------------------
# money(): negatives and missing values (Market Change is negative in 2022)
# ---------------------------------------------------------------------------
def test_money_format(monthly):
    assert metrics.money(12_729_572_078.86) == "$12.73B"
    assert metrics.money(77_513_055.26) == "$77.5M"
    assert metrics.money(-1_200_000) == "-$1.2M"
    assert metrics.money(float("nan")) == "n/a"
    assert metrics.money(None) == "n/a"
    mc_2022 = metrics.growth_split(monthly, 2022)["market_change"]
    assert mc_2022 < 0
    assert metrics.money(mc_2022) == "-$777.7M"
