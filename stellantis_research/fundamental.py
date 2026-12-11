"""Correlated operating paths, financing and valuation in EUR millions."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SPECIFICATIONS = ("normalized_terminal_book_stakes", "cash_flow_continuity", "earnings_based_stakes",
                  "continuity_and_earnings_stakes", "gradual_convergence_and_earnings_stakes")
QUANTILES = np.array([0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99])


def save_table(out, name, frame):
    frame.to_csv(out / f"{name}.csv", index=False, encoding="utf-8", float_format="%.10g")


def weighted_quantile(values, weights, probs=QUANTILES):
    order = np.argsort(values, kind="stable")
    cdf = np.cumsum(weights[order])
    cdf[-1] = 1.0
    locations = np.searchsorted(cdf, np.maximum(0, probs - 5e-13), side="left")
    return values[order[locations]]


def correlation_matrix(cfg, strength=1.0):
    loadings = np.array(list(cfg["factor_loadings"].values()))
    identity = np.eye(len(loadings))
    shared = loadings @ loadings.T
    if np.any(np.diag(shared) >= 1) or not 0 <= strength <= 1:
        raise ValueError("Factor loadings must leave positive independent variance and correlation strength must be in [0,1]")
    return identity + strength * (shared - np.diag(np.diag(shared)))


def persistent_shocks(iid, cfg, strength=1.0):
    if not 0 <= cfg["ar1"] < 1:
        raise ValueError("AR coefficient must be stationary")
    corr = correlation_matrix(cfg, strength)
    draws = iid @ np.linalg.cholesky(corr).T
    phi = cfg["ar1"]
    for t in range(1, draws.shape[1]):
        draws[:, t] = phi * draws[:, t - 1] + np.sqrt(1 - phi**2) * draws[:, t]
    return draws


def simulate(z, a, v, base, c, cfg, parameter_scale=1.0, price_shift=0.0, demand_elasticity=0.0,
             competitive_response=1.0):
    """Apply driver shocks, then fund the resulting cash flows subject to capacity."""
    factor_names = list(cfg["factor_loadings"])
    capped = np.clip(z, -cfg["innovation_clip_sd"], cfg["innovation_clip_sd"])
    f = {key: capped[:, :, i] * cfg["one_sd"][key] * parameter_scale for i, key in enumerate(factor_names)}
    n, periods, _ = z.shape
    ones = np.ones(n)
    opening_debt = a["debt_existing"][0] + a["debt_new"][0] + a["rcf"][0]
    debt = ones * opening_debt
    liquid = debt + a["net_financial_position"][0]
    fs_equity = ones * (a["fs_portfolio"][0] - a["fs_debt"][0])
    shares = ones * a["shares"][0]
    previous_wc = ones * (a["inventory"][0] + a["receivables"][0] - a["payables"][0])
    opening_stock = c["opening_dealer_stock"] + base["dealer_stock_change"][0]
    dealer_stock = ones * opening_stock
    reference_stock = opening_stock + np.cumsum(base["dealer_stock_change"][1:])
    rcf = ones * a["rcf"][0]
    previous_warranty = np.zeros(n)
    warranty_balance = np.zeros(n)
    demand_center = np.cumprod(1 + np.array([c["market_growth_2027"], c["market_growth_2028"],
                                           *([cfg["post_2028_industry_growth_center"]] * (periods - 2))]))
    share_center = [c["share_2027"], *([c["share_2028"]] * (periods - 1))]
    rows, max_checks = [], {}

    def check(key, lhs, rhs):
        error = float(np.max(np.abs(lhs - rhs)))
        max_checks[key] = max(error, max_checks.get(key, 0.0))

    for t in range(periods):
        j = t + 1
        x = {k: arr[:, t] for k, arr in f.items()}
        credit = x["credit"] / cfg["one_sd"]["credit"]
        demand = np.exp(x["demand"])
        share = np.clip(share_center[t] * np.exp(x["share"]), 0.002, 0.35)
        price_volume_multiplier = (1 + price_shift) ** (-demand_elasticity * competitive_response)
        retail = base["retail"][j] * demand * share / share_center[t] * price_volume_multiplier
        fleet = base["fleet"][j] * np.exp(0.6 * x["demand"] + 0.3 * x["share"]) * price_volume_multiplier
        deliveries = retail + fleet
        delivery_gap = deliveries - base["retail"][j] - base["fleet"][j]
        overhang = (dealer_stock - reference_stock[t] + base["dealer_stock_change"][j]) / opening_stock - delivery_gap / base["wholesale"][j]
        target_stock = reference_stock[t] + cfg["dealer_inventory_target_response"] * delivery_gap
        carry = cfg["dealer_inventory_deviation_carry"]
        adjusted_stock = np.maximum(0, target_stock + carry * (dealer_stock - reference_stock[t] + base["dealer_stock_change"][j]))
        wholesale = deliveries + adjusted_stock - dealer_stock
        check("dealer inventory roll-forward", adjusted_stock, dealer_stock + wholesale - deliveries)

        fx = base["fx"][j] * np.exp(x["fx"])
        translation = base["fx_translation"][j] * base["fx"][j] / fx
        cc_base = a["na_revenue"][j] / base["fx_translation"][j]
        vehicle_rpu = cc_base * cfg["priced_vehicle_share_of_na_revenue"] / base["wholesale"][j]
        dprice = np.clip(price_shift + x["pricing"] + cfg["demand_to_price"] * (demand - 1) -
                         cfg["inventory_pressure_to_price"] * overhang, -0.22, 0.22)
        na_revenue = translation * (cc_base + (wholesale - base["wholesale"][j]) * vehicle_rpu + wholesale * vehicle_rpu * dprice)
        unit_contribution = c["na_contribution"] * np.exp(x["contribution"])
        volume_profit = (wholesale - base["wholesale"][j]) * unit_contribution + base["wholesale"][j] * (
            unit_contribution - c["na_contribution"]) * cfg["contribution_exposure_on_existing_units"]
        savings_multiplier = np.clip(1 + x["savings"] + 1.4 * (wholesale / base["wholesale"][j] - 1), 0, 2)
        warranty_accrual = x["warranty"] * wholesale * translation
        warranty_settlement = cfg["warranty_current_cash_fraction"] * warranty_accrual + (
            1 - cfg["warranty_current_cash_fraction"]) * previous_warranty
        warranty_end = warranty_balance + warranty_accrual - warranty_settlement
        na_aoi = (a["na_aoi"][j] / base["fx_translation"][j] + volume_profit +
                  wholesale * vehicle_rpu * dprice * cfg["manufacturer_price_flowthrough"]) * translation + (
                  savings_multiplier - 1) * base["na_savings"][j] - warranty_accrual
        eu_revenue = a["europe_revenue"][j] * np.exp(0.65 * x["demand"] + x["europe"])
        eu_aoi = a["europe_aoi"][j] + cfg["europe_incremental_margin"] * (
            eu_revenue - a["europe_revenue"][j]) + eu_revenue * x["europe"] + (savings_multiplier - 1) * base["europe_savings"][j]
        other_revenue = sum(a[key][j] for key in ("mea_revenue", "sa_revenue", "ap_revenue", "other_revenue"))
        group_revenue = na_revenue + eu_revenue + other_revenue
        # Fixed remaining geography and baseline cost adjustments, with a separate captive result.
        industrial_aoi = na_aoi + eu_aoi + a["industrial_aoi"][j] - a["na_aoi"][j] - a["europe_aoi"][j]
        fs_portfolio = a["fs_portfolio"][j] * np.exp(0.40 * np.log(deliveries / (base["retail"][j] + base["fleet"][j])) - 0.028 * credit)
        advance = np.clip(cfg["fs_advance_center"] - cfg["fs_advance_credit_loading"] * credit, *cfg["fs_advance_range"])
        fs_required = fs_portfolio * (1 - advance)
        fs_aoi = fs_portfolio * (a["fs_aoi"][j] / a["fs_portfolio"][j] - cfg["fs_pretax_margin_credit_loading"] * credit)
        fs_net = fs_aoi - c["fs_tax"] * np.maximum(fs_aoi, 0)
        fs_after_profit = fs_equity + fs_net
        fs_parent_support = np.maximum(0, fs_required - fs_after_profit)
        fs_distributions = np.minimum(np.maximum(0, fs_after_profit - fs_required),
                                      cfg["fs_max_earnings_payout"] * np.maximum(fs_net, 0))
        fs_closing = fs_after_profit + fs_parent_support - fs_distributions
        group_aoi = industrial_aoi + a["jv_profit"][j] + fs_aoi

        base_debt_previous = a["debt_existing"][j-1] + a["debt_new"][j-1] + a["rcf"][j-1]
        net_finance_cost = a["interest"][j] + (debt - base_debt_previous) * c["industrial_debt_cost"] + debt * x["credit"]
        industrial_pbt = industrial_aoi + a["jv_profit"][j] - a["aoi_adjustments"][j] - net_finance_cost
        industrial_tax = np.maximum(0, industrial_pbt + a["book_tax_da"][j]) * c["tax_current"]
        pbt = industrial_pbt + fs_aoi
        group_earnings = pbt - industrial_tax - np.maximum(fs_aoi, 0) * c["fs_tax"]
        common_earnings = group_earnings - a["nci_profit"][j] - c["annual_coupon"]

        capex = a["capex"][j] * np.exp(x["capex"] + 0.22 * x["demand"])
        development = a["development"][j] * np.exp(x["development"])
        cost_proxy = group_revenue - group_aoi + (a["group_aoi"][j] - a["segment_aoi"][j])
        base_cost_proxy = a["group_revenue"][j] - a["segment_aoi"][j]
        inventory = a["inventory"][j] * cost_proxy / base_cost_proxy * np.exp(x["working_capital"] +
                    0.14 * (adjusted_stock - reference_stock[t]) / opening_stock)
        receivables = a["receivables"][j] * group_revenue / a["group_revenue"][j] * np.exp(x["working_capital"])
        payables = a["payables"][j] * cost_proxy / base_cost_proxy * np.exp(-0.40 * x["working_capital"])
        closing_wc = inventory + receivables - payables
        wc_flow = previous_wc - closing_wc
        wc_delta = wc_flow - a["working_capital_flow"][j]
        warranty_cash_bridge = warranty_accrual - warranty_settlement
        delta_invest = capex + development - a["capex"][j] - a["development"][j]
        # The upstream baseline includes captive earnings in company-style IFCF. Remove its pre-tax AOI,
        # restore group cash tax and deduct modeled industrial tax with no loss refunds.
        ifcf = (a["industrial_fcf"][j] - a["fs_aoi"][j] + a["cash_tax"][j] - industrial_tax +
                industrial_aoi - a["industrial_aoi"][j] - (net_finance_cost - a["interest"][j]) +
                wc_delta + warranty_cash_bridge - delta_invest)
        unlevered_tax = np.maximum(0, industrial_aoi + a["book_tax_da"][j]) * c["tax_nopat"]
        nopat = industrial_aoi - unlevered_tax
        fcff = a["unlevered_fcf"][j] + nopat - a["industrial_nopat"][j] + wc_delta + warranty_cash_bridge - delta_invest
        common_fcf = ifcf - c["annual_coupon"] - fs_parent_support + fs_distributions

        maturities = np.minimum(debt, -a["maturities"][j])
        refinanced = maturities * np.clip(cfg["refinancing_center"] - cfg["refinancing_credit_loading"] * credit, 0, 1)
        before_draw = liquid + common_fcf - maturities + refinanced
        line_capacity = c["rcf_limit"] * np.clip(cfg["committed_line_access_fraction"] - cfg["line_credit_loading"] * credit, 0, 1)
        draw = np.minimum(np.maximum(0, c["minimum_cash"] - before_draw), np.maximum(0, line_capacity - rcf))
        debt_end = debt - maturities + refinanced + draw
        before_equity = before_draw + draw
        earnings_proxy = cfg["equity_earnings_multiple_for_issuance"] * np.maximum(common_earnings, 0)
        indicative_issue_price = earnings_proxy / shares * (1 - cfg["equity_issuance_discount"])
        max_raise = np.minimum(cfg["maximum_equity_cash_per_year_eurm"],
                               cfg["maximum_new_share_fraction_per_year"] * shares * indicative_issue_price)
        equity = np.where((credit < cfg["equity_max_credit_z"]) & (common_earnings > 0),
                          np.minimum(np.maximum(0, c["minimum_cash"] - before_equity), max_raise), 0)
        new_shares = np.divide(equity, indicative_issue_price, out=np.zeros(n), where=indicative_issue_price > 0)
        liquid_end = before_equity + equity
        shortfall = np.maximum(0, c["minimum_cash"] - liquid_end)
        net_debt = debt_end - liquid_end

        check("operating revenue bridge", group_revenue, na_revenue + eu_revenue + other_revenue)
        check("group AOI bridge", group_aoi, industrial_aoi + a["jv_profit"][j] + fs_aoi)
        check("common earnings bridge", common_earnings, group_earnings - a["nci_profit"][j] - c["annual_coupon"])
        check("captive equity roll-forward", fs_closing, fs_equity + fs_net + fs_parent_support - fs_distributions)
        check("warranty accrual to cash", warranty_end - warranty_balance, warranty_accrual - warranty_settlement)
        check("industrial funding cash roll-forward", liquid_end - liquid, common_fcf - maturities + refinanced + draw + equity)
        check("industrial debt roll-forward", debt_end - debt, -maturities + refinanced + draw)
        check("net debt eliminates gross debt financing", net_debt - (debt - liquid), -common_fcf - equity)
        check("share issuance cash identity", new_shares * indicative_issue_price, equity)
        check("required cash and funding shortfall", np.maximum(liquid_end, c["minimum_cash"]) - liquid_end, shortfall)
        check("committed line draw cap", np.maximum(draw - np.maximum(0, line_capacity - rcf), 0), 0)
        check("new share issuance cap", np.maximum(new_shares - cfg["maximum_new_share_fraction_per_year"] * shares, 0), 0)
        check("captive equity requirement", np.maximum(fs_required - fs_closing, 0), 0)

        rows.append(dict(industry_demand_index=100 * demand_center[t] * demand, market_share_proxy=share,
                         wholesale_thousands=wholesale, na_revenue=na_revenue, group_revenue=group_revenue,
                         na_aoi=na_aoi, group_aoi=group_aoi, industrial_aoi=industrial_aoi, industrial_nopat=nopat,
                         group_earnings=group_earnings, common_earnings=common_earnings, industrial_fcf=ifcf,
                         common_fcf=common_fcf, unlevered_fcf=fcff, net_debt=net_debt, liquid_assets=liquid_end,
                         shortfall=shortfall, maturities=maturities, refinanced=refinanced, rcf_draw=draw,
                         equity_cash=equity, new_shares=new_shares, fs_parent_support=fs_parent_support,
                         fs_distributions=fs_distributions, fs_net=fs_net, fs_required=fs_required,
                         net_finance_cost=net_finance_cost, capex=capex, development=development,
                         dealer_inventory=adjusted_stock, price_shock=dprice, warranty_accrual=warranty_accrual,
                         warranty_settlement=warranty_settlement, working_capital_flow=wc_flow, fx=fx,
                         net_savings=(savings_multiplier - 1) * (base["na_savings"][j] + base["europe_savings"][j]),
                         shares=shares + new_shares))
        debt, liquid, fs_equity, shares = debt_end, liquid_end, fs_closing, shares + new_shares
        previous_wc, dealer_stock, rcf = closing_wc, adjusted_stock, rcf + draw
        previous_warranty, warranty_balance = warranty_accrual, warranty_end

    path = {name: np.stack([row[name] for row in rows], axis=1) for name in rows[0]}
    path["cumulative_burn"] = -np.cumsum(path["industrial_fcf"], axis=1)
    path["gross_negative_years_cash_burn"] = np.cumsum(np.maximum(-path["industrial_fcf"], 0), axis=1)
    path["funding_gap_to_date"] = np.maximum.accumulate(path["shortfall"], axis=1)
    path["dilution_fraction"] = path["shares"] / a["shares"][0] - 1
    if any(err > 1e-7 for err in max_checks.values()) or not all(np.isfinite(arr).all() for arr in path.values()):
        raise ArithmeticError(f"Nonfinite path or failed accounting identity: {max_checks}")
    val, reverse = value_paths(path, f, a, v, c, cfg)
    return path, val, reverse, max_checks


def value_paths(path, f, a, v, c, cfg):
    periods = path["unlevered_fcf"].shape[1]
    credit = f["credit"].mean(axis=1)
    wacc = np.clip(v["wacc"] + 0.45 * credit, c["terminal_growth"] + 0.025, 0.20)
    cost_of_equity = np.clip(v["cost_of_equity"] + 0.5 * credit, 0.06, 0.25)
    growth = c["terminal_growth"]
    discount = np.power(1 + wacc[:, None], -a["discount_period"][None, 1:])
    end_period = np.log(1 / v["terminal_discount"]) / np.log(1 + v["wacc"])
    discount_terminal = np.power(1 + wacc, -end_period)
    explicit_pv = np.sum(path["unlevered_fcf"] * discount, axis=1)

    fs_ke = np.maximum(c["fs_growth"] + 0.03, c["fs_ke"] + 0.55 * credit)
    fs_discount = np.power(1 + fs_ke[:, None], -(np.arange(periods) + 0.5))
    fs_net_transfers = path["fs_distributions"] - path["fs_parent_support"]
    fs_terminal_net = path["fs_net"][:, -1] * (1 + c["fs_growth"]) - path["fs_required"][:, -1] * c["fs_growth"]
    fs_value = (fs_net_transfers * fs_discount).sum(axis=1) + fs_terminal_net / (
        fs_ke - c["fs_growth"]) / (1 + fs_ke) ** periods
    non_jv_bridge = v["opening_net_cash_normalized"] - c["hybrid_principal"] - c["pension"] * (
        1 - c["tax_nopat"]) - a["nci_equity"][0] + fs_value
    book_stakes = c["jv_book_factor"] * (a["jv_book"][0] + (a["jv_contribution"][None, 1:] * discount).sum(axis=1))
    earnings_stakes = max(a["jv_profit"][1], 0) / cost_of_equity
    issue_pv = np.sum(path["equity_cash"] * discount, axis=1)
    diluted_shares = path["shares"][:, -1] + c["awards"]
    pretax = v["terminal_pretax"] + (path["industrial_aoi"][:, -1] - a["industrial_aoi"][-1]) * (1 + growth)
    normalized_nopat = pretax - np.maximum(pretax, 0) * c["tax_nopat"]
    original_terminal = normalized_nopat * (1 - growth / (wacc + c["ronic_spread"])) / (wacc - growth)
    continuity_terminal = path["unlevered_fcf"][:, -1] * (1 + growth) / (wacc - growth)

    ronic = np.clip(cfg["terminal_ronic_center"] + f["terminal"][:, -1], *cfg["terminal_ronic_range"])
    last_nopat = path["industrial_nopat"][:, -1]
    last_other_cash_needs = last_nopat - path["unlevered_fcf"][:, -1]
    fade_pv = np.zeros_like(wacc)
    fade_horizon = cfg["terminal_fade_years"]
    for t in range(1, fade_horizon + 1):
        alpha = t / fade_horizon
        nopat = (1 - alpha) * last_nopat * (1 + growth) ** t + alpha * normalized_nopat * (1 + growth) ** (t - 1)
        cash_needs = (1 - alpha) * last_other_cash_needs * (1 + growth) ** t + alpha * np.maximum(nopat, 0) * growth / ronic
        fade_fcff = nopat - cash_needs
        fade_pv += fade_fcff / (1 + wacc) ** (end_period + t - 0.5)
    fade_pv += fade_fcff * (1 + growth) / (wacc - growth) / (1 + wacc) ** (end_period + fade_horizon)

    terminal_pvs = (original_terminal * discount_terminal, continuity_terminal * discount_terminal,
                    original_terminal * discount_terminal, continuity_terminal * discount_terminal, fade_pv)
    stakes = (book_stakes, book_stakes, earnings_stakes, earnings_stakes, earnings_stakes)
    valuations = {name: np.maximum(0, explicit_pv + term + non_jv_bridge + stake + issue_pv) / diluted_shares
                  for name, term, stake in zip(SPECIFICATIONS, terminal_pvs, stakes)}
    reverse_components = dict(explicit_pv=explicit_pv, adjusted_equity_bridge=non_jv_bridge + earnings_stakes + issue_pv,
                              diluted_shares=diluted_shares, wacc=wacc, growth=growth,
                              terminal_discount=discount_terminal, fs_value=fs_value, ronic=ronic)
    return valuations, reverse_components


def summarize(values):
    values = np.asarray(values)
    if values.size == 0:
        return {"n": 0, "mean": np.nan, "mean_mcse": np.nan, "sd": np.nan, "skewness": np.nan,
                **{f"p{round(100*q):02d}": np.nan for q in QUANTILES}}
    sigma = values.std()
    return {"n": len(values), "mean": values.mean(), "mean_mcse": sigma / np.sqrt(len(values)), "sd": sigma,
            "skewness": np.mean(((values - values.mean()) / sigma)**3) if sigma else np.nan,
            **{f"p{round(100*q):02d}": v for q, v in zip(QUANTILES, np.quantile(values, QUANTILES))}}


def event_summary(event):
    p = np.mean(event)
    return p, np.sqrt(p * (1 - p) / len(event))


def write_path_results(out, path, values, reverse, years, spot, audit):
    save_table(out, "fundamental_annual_distributions", pd.DataFrame([
        {"year": year, "metric": metric, **summarize(arr[:, i])}
        for i, year in enumerate(years) for metric, arr in path.items()]))
    events = []
    for i, year in enumerate(years):
        for definition, mask in (
            ("negative_industrial_fcf", path["industrial_fcf"][:, i] < 0),
            ("shortfall_this_year", path["shortfall"][:, i] > 1e-7),
            ("shortfall_by_year", path["funding_gap_to_date"][:, i] > 1e-7),
            ("negative_liquid_assets", path["liquid_assets"][:, i] < 0),
            ("equity_issuance_by_year", path["dilution_fraction"][:, i] > 1e-10),
        ):
            p, se = event_summary(mask)
            events.append({"year": year, "event": definition, "probability": p, "mcse": se})
    save_table(out, "fundamental_events", pd.DataFrame(events))
    funded = path["funding_gap_to_date"][:, -1] <= 1e-7
    distributions = []
    for name, valuation in values.items():
        for selection, mask in {"all_operating_paths": np.ones_like(funded), "funded_through_2031": funded}.items():
            selected = valuation[mask]
            distributions.append({"specification": name, "selection": selection, "reference_eur": spot,
                                  "share_above_reference": np.mean(selected > spot) if len(selected) else np.nan,
                                  "share_floored_at_zero": np.mean(selected == 0) if len(selected) else np.nan,
                                  **summarize(selected)})
    save_table(out, "fundamental_valuation_specs", pd.DataFrame(distributions))

    required_fcff = (spot * reverse["diluted_shares"] - reverse["explicit_pv"] - reverse["adjusted_equity_bridge"]) * (
        reverse["wacc"] - reverse["growth"]) / reverse["terminal_discount"]
    save_table(out, "break_even_cash_flow", pd.DataFrame([
        {"metric": "required_first_terminal_fcf_eurm_for_reference_price", **summarize(required_fcff)},
        {"metric": "projected_continuity_first_terminal_fcf_eurm", **summarize(path["unlevered_fcf"][:, -1] * (1 + reverse["growth"]))},
        {"metric": "incremental_terminal_fcf_required_eurm", **summarize(required_fcff - path["unlevered_fcf"][:, -1] * (1 + reverse["growth"]))}
    ]))
    save_table(out, "path_accounting_checks", pd.DataFrame([
        {"identity": key, "max_abs_difference": val, "tolerance": 1e-7, "pass": val <= 1e-7}
        for key, val in audit.items()]))


def grouped_sensitivity(iid, shocks, val, a, v, extra, ctrl, cfg, spot, n_sens, out):
    comparison = []
    core = SPECIFICATIONS[3]
    for label, strength, scale in [
        *( (f"innovation_correlation_{s:g}", s, 1.0) for s in cfg["correlation_scenarios"]),
        *( (f"underwriting_shocks_{s:g}x", 1.0, s) for s in cfg["parameter_scale_scenarios"]),
    ]:
        current = persistent_shocks(iid[:n_sens], cfg, strength)
        operating, valuations, _, _ = simulate(current, a, v, extra, ctrl, cfg, scale)
        comparison.append({"sensitivity": label, "correlation_strength": strength, "scale": scale,
                           "probability_negative_2028_ifcf": np.mean(operating["industrial_fcf"][:, 1] < 0),
                           "probability_shortfall_by_2028": np.mean(operating["funding_gap_to_date"][:, 1] > 1e-7),
                           "probability_shortfall_by_2031": np.mean(operating["funding_gap_to_date"][:, -1] > 1e-7),
                           "probability_above_reference": np.mean(valuations[core] > spot),
                           **summarize(valuations[core])})
    save_table(out, "fundamental_parameter_correlation_sensitivity", pd.DataFrame(comparison))

    funding = []
    for name, modifications in cfg["funding_sensitivities"].items():
        stress_cfg = {**cfg, **modifications}
        operating, valuations, _, _ = simulate(shocks[:n_sens], a, v, extra, ctrl, stress_cfg)
        funding.append({"scenario": name, "n": n_sens, "refinancing_center": stress_cfg["refinancing_center"],
                        "line_access_center": stress_cfg["committed_line_access_fraction"],
                        "maximum_annual_equity_eurm": stress_cfg["maximum_equity_cash_per_year_eurm"],
                        "shortfall_through_2028": np.mean(operating["funding_gap_to_date"][:, 1] > 1e-7),
                        "shortfall_through_2031": np.mean(operating["funding_gap_to_date"][:, -1] > 1e-7),
                        "negative_liquid_assets_2031": np.mean(operating["liquid_assets"][:, -1] < 0),
                        "mean_equity_value_eur": valuations[core].mean()})
    save_table(out, "funding_assumption_sensitivity", pd.DataFrame(funding))

    # Hold correlated peers fixed and replace the driver's Gaussian residual with its conditional mean.
    # All annual innovations use the same AR coefficient, making this a path-level projection.
    corr = correlation_matrix(cfg)
    drivers = list(cfg["factor_loadings"])
    base_values = val[core][:n_sens]
    ranked = []
    for j, name in enumerate(drivers):
        partners = np.arange(len(drivers)) != j
        projection = np.linalg.solve(corr[np.ix_(partners, partners)], corr[partners, j])
        remove_residual = shocks[:n_sens].copy()
        remove_residual[:, :, j] = remove_residual[:, :, partners] @ projection
        _, changed, _, _ = simulate(remove_residual, a, v, extra, ctrl, cfg)
        gap = changed[core] - base_values
        ranked.append({"driver": name, "paired_rms_change_eur": np.sqrt(np.mean(gap**2)),
                       "mean_signed_change_eur": gap.mean(),
                       "variance_change_eur2": base_values.var() - changed[core].var(),
                       "mean_change_mcse": gap.std() / np.sqrt(len(gap)),
                       "probability_above_spot_change": np.mean(changed[core] > spot) - np.mean(base_values > spot)})
    save_table(out, "conditional_driver_importance", pd.DataFrame(ranked).sort_values("paired_rms_change_eur", ascending=False))
    corr_table = pd.DataFrame(corr, index=drivers, columns=drivers).rename_axis("driver").reset_index()
    save_table(out, "innovation_correlation", corr_table)


def break_even_price(out, shape, a, v, extra, control, cfg, spot):
    zero = np.zeros((1, *shape))
    rows = []
    for shift in np.linspace(-0.10, 0.15, 101):
        cash, valuations, _, _ = simulate(zero, a, v, extra, control, cfg, price_shift=shift)
        rows.append({"persistent_eligible_vehicle_price_shift": shift, "ifcf_2028_eurm": cash["industrial_fcf"][0, 1],
                     "shortfall_through_2031_eurm": cash["funding_gap_to_date"][0, -1],
                     **{k: float(values[0]) for k, values in valuations.items()}})
    table = pd.DataFrame(rows)
    save_table(out, "break_even_price_transmission_grid", table)
    brackets = []
    for name in SPECIFICATIONS:
        x = table["persistent_eligible_vehicle_price_shift"].to_numpy()
        z = table[name].to_numpy() - spot
        crossed = np.flatnonzero((z[:-1] < 0) & (z[1:] >= 0))
        if len(crossed):
            i = crossed[0]
            root = x[i] - z[i] * (x[i + 1] - x[i]) / (z[i + 1] - z[i])
            brackets.append({"specification": name, "lower_shift": x[i], "upper_shift": x[i+1],
                             "interpolated_break_even": root, "reference_eur": spot})
        else:
            brackets.append({"specification": name, "reference_eur": spot})
    save_table(out, "break_even_price_threshold", pd.DataFrame(brackets))


def chart_style():
    plt.rcParams.update({"figure.dpi": 125, "savefig.dpi": 220, "font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.right": False, "axes.spines.top": False, "axes.axisbelow": True,
                         "axes.labelcolor": "#334155", "text.color": "#172B3D", "axes.titleweight": "bold",
                         "axes.grid": True, "grid.color": "#E4EAF0", "grid.linewidth": 0.7})


def plot_fundamentals(out, path, val, years, spot, input_label):
    chart_style()
    blue, red = "#176C8C", "#AD4C40"
    fig, ax = plt.subplots(figsize=(9, 4.9), layout="constrained")
    fcf = path["industrial_fcf"] / 1000
    p05, p25, med, p75, p95 = np.quantile(fcf, [0.05, 0.25, 0.50, 0.75, 0.95], axis=0)
    ax.fill_between(years, p05, p95, color=blue, alpha=0.15, label="5th–95th percentile")
    ax.fill_between(years, p25, p75, color=blue, alpha=0.29, label="25th–75th percentile")
    ax.plot(years, med, "o-", lw=2.2, color=blue, label="Median")
    ax.axhline(0, color=red, lw=1)
    ax.set(xticks=years, ylabel="Industrial free cash flow (€bn)", title="Industrial free cash flow distribution")
    ax.legend(frameon=False, ncol=3, loc="upper center")
    ax.text(0.01, 0.015, input_label, transform=ax.transAxes, fontsize=8)
    fig.savefig(out / "industrial_fcf_fan.png", facecolor="white")
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
    panels = (("na_aoi", "North America AOI"), ("group_earnings", "Consolidated net earnings"),
              ("cumulative_burn", "Cumulative industrial cash burn"), ("net_debt", "Industrial net debt"),
              ("common_earnings", "Common earnings"), ("shortfall", "Funding shortfall"))
    for ax, (key, label) in zip(axes.ravel(), panels):
        data = path[key][:, 1] / 1000
        ax.hist(data, bins=48, weights=np.full(len(data), 100 / len(data)), color=blue, alpha=0.76)
        ax.axvline(np.median(data), color=red, lw=1.4)
        ax.set(title=label, xlabel="€bn", ylabel="Paths per bin (%)")
    fig.suptitle(f"Financial outcomes in {years[1]}", weight="bold")
    fig.text(0.02, 0.01, input_label, fontsize=8)
    fig.savefig(out / f"financial_distributions_{years[1]}.png", facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5.3), layout="constrained")
    names = ("Normalized + book stakes", "Continuity + book stakes", "Normalized + earnings stakes",
             "Continuity + earnings stakes", "Gradual fade + earnings stakes")
    colors = ("#8B96A5", "#1C6687", "#5A4C91", "#126C5B", "#9B5340")
    styles = ("--", "--", "-", "-", "-")
    for name, short, color, style in zip(SPECIFICATIONS, names, colors, styles):
        x = np.sort(val[name]); n = len(x)
        idx = np.unique(np.concatenate((np.arange(0, n, max(1, n // 400)), [n - 1, np.searchsorted(x, 0, side="right") - 1])))
        idx = idx[idx >= 0]
        ax.step(x[idx], (idx + 1) / n, where="post", lw=2, ls=style, label=short, color=color)
    ax.axvline(spot, color="#253140", ls="--", lw=1.1, label="Input reference price")
    ax.set(xlim=(0, max(spot * 2, max(np.quantile(v, .99) for v in val.values()))), ylim=(0, 1.025),
           xlabel="Conditional equity value (€ per share)", ylabel="Share of simulated paths at or below value",
           title="Equity value across valuation specifications")
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    fig.text(0.02, 0.01, input_label, fontsize=8)
    fig.savefig(out / "conditional_equity_value_cdf.png", facecolor="white")
    plt.close(fig)
