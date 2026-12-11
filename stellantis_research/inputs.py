"""Read portable annual underwriting anchors and check their input contract."""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data/synthetic_anchors.json"
CONFIG = ROOT / "config/simulation_parameters.json"

ANNUAL = """
    aoi_adjustments book_tax_da capex cash_tax debt_existing debt_new development
    discount_period europe_aoi europe_revenue fs_aoi fs_debt fs_portfolio group_aoi
    group_revenue industrial_aoi industrial_fcf industrial_nopat interest inventory
    jv_book jv_contribution jv_profit maturities na_aoi na_revenue nci_equity
    nci_profit net_financial_position payables rcf receivables segment_aoi shares
    unlevered_fcf working_capital_flow ap_revenue mea_revenue other_revenue sa_revenue
""".split()
CORRECTED_ANNUAL = """
    na_revenue na_aoi group_revenue group_aoi industrial_nopat industrial_fcf unlevered_fcf
    common_fcf common_earnings spendable debt_existing debt_new rcf shares
    net_financial_position pbt maturities common_dividends cash_hybrid discount_period
    fs_valuation nci_equity jv_book jv_contribution jv_profit planned_equity forced_equity nci_profit gap
""".split()
SCALAR = "cost_of_equity opening_net_cash_normalized terminal_discount terminal_nopat terminal_pretax wacc".split()
CORRECTED_SCALAR = "cost_of_equity equity_bridge issuance_pv opening_net_cash_normalized terminal_discount wacc".split()
VOLUMES = "dealer_stock_change europe_savings fleet fx fx_translation na_savings retail wholesale".split()
CONTROLS = """
    annual_coupon awards fs_growth fs_ke fs_tax hybrid_principal industrial_debt_cost jv_book_factor
    market_growth_2027 market_growth_2028 minimum_cash na_contribution opening_dealer_stock
    pension rcf_limit ronic_spread share_2027 share_2028 tax_current tax_nopat terminal_growth
""".split()
FINANCING = """
    bond_capacity bond_cost cash_yield cost_rcf equity_capacity growth issue_discount issue_multiple
    liquid_securities pnl_loss_tax refinancing ronic share_cap spot strong_price strong_ronic
""".split()


def numeric_fields(data, keys, section, length=None):
    values = {}
    for key in keys:
        raw = data.get(key)
        if raw is None:
            raise ValueError(f"Missing {section}.{key}")
        value = np.asarray(raw)
        if value.dtype.kind not in "iuf" or value.shape != (() if length is None else (length,)):
            raise ValueError(f"{section}.{key} needs " + ("a number" if length is None else f"{length} numbers"))
        if not np.isfinite(value).all():
            raise ValueError(f"{section}.{key} must be finite")
        values[key] = float(value) if length is None else value.astype(float)
    return values


def read_inputs(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["schema_version"] != 1 or data["input_kind"] not in {"synthetic", "user_supplied"}:
        raise ValueError("Use schema version 1 and an input kind of synthetic or user_supplied")
    years = np.asarray(data["years"])
    if years.shape != (6,) or years.dtype.kind not in "iu" or not np.all(np.diff(years) == 1):
        raise ValueError("Provide one opening year and five consecutive forecast years")
    for section, annual_keys, scalar_keys in (
        ("upstream", ANNUAL, SCALAR), ("corrected", CORRECTED_ANNUAL, CORRECTED_SCALAR)
    ):
        anchor = data[section]
        anchor["annual"] = numeric_fields(anchor["annual"], annual_keys, f"{section}.annual", len(years))
        anchor["valuation"] = numeric_fields(anchor["valuation"], scalar_keys, f"{section}.valuation")
        if np.any(anchor["annual"]["shares"] <= 0) or np.any(anchor["annual"]["maturities"] > 0):
            raise ValueError(f"{section} requires positive shares and nonpositive debt maturity outflows")
        if not 0 < anchor["valuation"]["terminal_discount"] <= 1:
            raise ValueError(f"{section} valuation needs a positive terminal discount factor at or below one")
    extras = numeric_fields(data["volume_anchors"], VOLUMES, "volume_anchors", len(years))
    if any(np.any(extras[key] <= 0) for key in ("fx", "fx_translation", "wholesale", "retail")):
        raise ValueError("FX and core volume anchors must be positive")
    np.testing.assert_allclose(extras["retail"] + extras["fleet"] + extras["dealer_stock_change"],
                               extras["wholesale"], atol=1e-7, rtol=0, err_msg="Input wholesale bridge")
    data["years"], data["volume_anchors"] = years, extras
    data["controls"] = numeric_fields(data["controls"], CONTROLS, "controls")
    data["financing"] = numeric_fields(data["financing"], FINANCING, "financing")
    data["zero_shock_valuation"] = numeric_fields(
        data["zero_shock_valuation"], ("continuity_earnings", "gradual_earnings", "strong_earnings"),
        "zero_shock_valuation",
    )
    weights = np.array([case["weight"] for case in data["scenarios"]], dtype=float)
    names = [case["name"] for case in data["scenarios"]]
    if len(names) < 2 or len(set(names)) != len(names) or np.any(weights < 0) or not np.isclose(weights.sum(), 1, atol=1e-10, rtol=0):
        raise ValueError("Use unique scenario names and nonnegative weights summing to one")
    if data["financing"]["spot"] <= 0:
        raise ValueError("Use a positive euro-per-share valuation reference")
    return data
