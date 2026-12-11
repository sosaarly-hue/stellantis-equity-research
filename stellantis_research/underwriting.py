"""Phase VI cash-flow re-anchoring, funding and valuation sensitivities."""

import numpy as np
import pandas as pd

from . import fundamental as mc


ELASTICITIES = (0, .5, 1, 1.5, 2, 3, 4, 5)
REFERENCE = mc.SPECIFICATIONS[3]


def summarize(values):
    data = mc.summarize(values)
    data["variance"] = data["sd"]**2
    return data


def deterministic_distribution(summary, seed, draws_count, out):
    w = summary.weight.to_numpy()
    draws = np.random.default_rng(seed).choice(len(w),draws_count,p=w)
    result = []
    for name in summary.columns[2:]:
        x = summary[name].to_numpy(float)
        if name == "peak_floor_deficit":
            x = np.maximum(x,0)
        mean = np.dot(w,x)
        var = np.dot(w,(x-mean)**2)
        quantiles = mc.weighted_quantile(x,w,np.array([.05,.25,.5,.75,.95]))
        result.append(dict(metric=name,exact_mean=mean,variance=var,sd=np.sqrt(var),
                           resample_mean=x[draws].mean(),sample_mean_se=np.sqrt(var/len(draws)),
                           **dict(zip(("p05","p25","p50","p75","p95"),quantiles))))
    mc.save_table(out,"exact_scenario_distribution",pd.DataFrame(result))
    ranked = summary.assign(resampled_count=np.bincount(draws,minlength=len(w)))
    mc.save_table(out,"deterministic_scenarios",ranked)
    inputs = summary.iloc[:, 2:]
    centered = inputs.to_numpy() - w @ inputs.to_numpy()
    covariance = centered.T @ (centered * w[:, None])
    mc.save_table(out, "exact_scenario_covariance",
                  pd.DataFrame(covariance, columns=inputs.columns, index=inputs.columns)
                  .rename_axis("metric").reset_index())


def transfer_cash_paths(path, origin, a, assumptions, controls, cfg, shocks):
    """Apply local baseline correction to the existing joint operating shocks and rerun annual funding."""
    b, u = a, assumptions
    n, periods = path["industrial_fcf"].shape
    pp = {name: path[name]-origin[name] for name in (
        "na_revenue","group_revenue","na_aoi","group_aoi","industrial_nopat","unlevered_fcf","common_earnings",
        "industrial_fcf","common_fcf","net_finance_cost")}
    for key in ("na_revenue","group_revenue","na_aoi","group_aoi","industrial_nopat","unlevered_fcf"):
        pp[key] += b[key][None,1:]
    credit_pos = list(cfg["factor_loadings"]).index("credit")
    credit = np.clip(shocks[:,:,credit_pos],-cfg["innovation_clip_sd"],cfg["innovation_clip_sd"])
    cash = np.full(n,b["spendable"][0])
    debt = [np.full(n,b[key][0]) for key in ("debt_existing","debt_new","rcf")]
    shares = np.full(n,b["shares"][0])
    opening_net_cash = b["net_financial_position"][0]
    rows = []
    for idx in range(periods):
        j = idx+1
        z = credit[:,idx]
        spread = cfg["one_sd"]["credit"]*z
        finance_delta = ((debt[0]-b["debt_existing"][idx])*controls["industrial_debt_cost"] +
                         (debt[1]-b["debt_new"][idx])*u["bond_cost"]+(debt[2]-b["rcf"][idx])*u["cost_rcf"] -
                         (cash-b["spendable"][idx])*u["cash_yield"]+sum(debt)*spread)
        new_vs_old_finance = finance_delta-pp["net_finance_cost"][:,idx]
        ind_fcf = b["industrial_fcf"][j]+pp["industrial_fcf"][:,idx]-new_vs_old_finance
        common_fcf = b["common_fcf"][j]+pp["common_fcf"][:,idx]-new_vs_old_finance
        tax_factor = 1-np.where(b["pbt"][j]>0,controls["tax_current"],u["pnl_loss_tax"])
        earnings = b["common_earnings"][j]+pp["common_earnings"][:,idx]-new_vs_old_finance*tax_factor
        maturity = np.full(n,-b["maturities"][j])
        refinance = maturity*np.clip(u["refinancing"]-cfg["refinancing_credit_loading"]*z,0,1)
        cash_before = cash+common_fcf-b["common_dividends"][j]-maturity+refinance
        floor = controls["minimum_cash"]
        need = np.maximum(0,floor-cash_before)
        line = controls["rcf_limit"]*np.clip(1-cfg["line_credit_loading"]*z,0,1)
        draw = np.minimum(need,np.maximum(0,line-debt[2]))
        new_bond = np.minimum(need-draw,u["bond_capacity"]*np.clip(1-.35*np.maximum(z,0),0,1))
        issue_price = u["issue_multiple"]*np.maximum(earnings,0)/shares*(1-u["issue_discount"])
        issue_cap = np.minimum(u["equity_capacity"],u["share_cap"]*shares*issue_price)
        issue = np.where(z<=cfg["equity_max_credit_z"],np.minimum(need-draw-new_bond,issue_cap),0)
        shares += np.divide(issue,issue_price,out=np.zeros(n),where=issue_price>0)
        cash = cash_before+draw+new_bond+issue
        debt = [debt[0]-maturity,debt[1]+refinance+new_bond,debt[2]+draw]
        liquidity = cash+u["liquid_securities"]+np.maximum(0,line-debt[2])
        unsecured = np.maximum(0,-liquidity)
        # Annual upper-bound payment-pressure proxy: cap the net modeled deficit at obligations due.
        due = maturity-refinance+b["cash_hybrid"][j]
        contractual = np.minimum(unsecured,due)
        net_cash = opening_net_cash+(cash-b["spendable"][0])-(sum(debt)-b["debt_existing"][0]-b["debt_new"][0]-b["rcf"][0])
        rows.append(dict(industrial_fcf=ind_fcf,common_fcf=common_fcf,common_earnings=earnings,
                         spendable_cash=cash,liquidity=liquidity,funding_gap=np.maximum(0,floor-cash),
                         hard_cash_requirement=unsecured,contractual_pressure=contractual,equity_raised=issue,
                         shares=shares.copy(),net_cash=net_cash,rcf_draw=draw,bonds_raised=new_bond))
    pp.update({k:np.stack([row[k] for row in rows],axis=1) for k in rows[0]})
    pp["cumulative_cash_burn"] = -np.cumsum(pp["industrial_fcf"],axis=1)
    pp["credit"] = credit
    return pp


def valuations(paths, prior, prior_zero, a, v, old_v, c, cfg, u):
    years = np.arange(1,6)
    g = u["growth"]
    credit_spread = cfg["one_sd"]["credit"]*paths["credit"].mean(axis=1)
    wacc = np.clip(v["wacc"]+.45*credit_spread,g+.025,.2)
    ke = np.clip(v["cost_of_equity"]+.5*credit_spread,.06,.25)
    factors = (1+wacc[:,None])**(-a["discount_period"][None,1:])
    end_period = np.log(1/v["terminal_discount"])/np.log(1+v["wacc"])
    discount_end = (1+wacc)**(-end_period)
    initial_discount = (1+wacc)**(-max(0,end_period-1826/365.25))
    # The small difference between year-end dates is recovered from the supplied equity bridge.
    initial_bridge_undiscounted = (v["opening_net_cash_normalized"]-c["hybrid_principal"]-c["pension"]*(1-c["tax_nopat"])
                                   +a["fs_valuation"][0]-a["nci_equity"][0]+max(0,a["jv_profit"][1])/v["cost_of_equity"])
    if abs(initial_bridge_undiscounted)>1e-9 and v["equity_bridge"]/initial_bridge_undiscounted>0:
        initial_time = -np.log(v["equity_bridge"]/initial_bridge_undiscounted)/np.log(1+v["wacc"])
        initial_discount = (1+wacc)**(-initial_time)
    terminal_fcff = paths["unlevered_fcf"][:,-1]
    nopat = paths["industrial_nopat"][:,-1]
    explicit = (paths["unlevered_fcf"]*factors).sum(axis=1)
    captive = a["fs_valuation"][0]+prior["fs_value"]-prior_zero["fs_value"][0]
    non_jv = v["opening_net_cash_normalized"]-c["hybrid_principal"]-c["pension"]*(1-c["tax_nopat"])+captive-a["nci_equity"][0]
    book_stake = c["jv_book_factor"]*(a["jv_book"][0]+(a["jv_contribution"][None,1:]*factors).sum(axis=1))
    earnings_stake = max(0,a["jv_profit"][1])/ke
    equity_issuance_pv = v["issuance_pv"] + ((paths["equity_raised"]-a["planned_equity"][None,1:]-a["forced_equity"][None,1:])*factors).sum(axis=1)
    shares = paths["shares"][:,-1]+c["awards"]
    terminal_nopat = old_v["terminal_nopat"]+(nopat-a["industrial_nopat"][-1])*(1+g)
    original_terminal = terminal_nopat*(1-g/(wacc+c["ronic_spread"]))/(wacc-g)
    continuity_terminal = terminal_fcff*(1+g)/(wacc-g)
    ronic = np.clip(u["ronic"]+prior["ronic"]-prior_zero["ronic"][0],*cfg["terminal_ronic_range"])
    terminal_nopat_path = nopat[:,None]*(1+g)**years
    jv_cost = a["jv_contribution"][-1]*(1+g)**years
    cash_needs = (nopat-terminal_fcff)[:,None]*(1+g)**years
    alpha = years/5
    gradual_fcff = terminal_nopat_path-(1-alpha)*cash_needs-alpha*(np.maximum(terminal_nopat_path,0)*g/ronic[:,None]+jv_cost)
    stronger_nopat = (terminal_nopat_path + alpha * paths["na_revenue"][:, -1, None] * u["strong_price"] *
                     cfg["priced_vehicle_share_of_na_revenue"] * cfg["manufacturer_price_flowthrough"] *
                     (1 - c["tax_nopat"]) * (1 + g) ** years)
    strong_fcff = stronger_nopat-(1-alpha)*cash_needs-alpha*(np.maximum(stronger_nopat,0)*g/u["strong_ronic"]+jv_cost)
    def fade_value(fcff):
        return (fcff/(1+wacc[:,None])**years).sum(axis=1)+fcff[:,-1]*(1+g)/(wacc-g)/(1+wacc)**5

    gradual_terminal = fade_value(gradual_fcff)
    strong_terminal = fade_value(strong_fcff)
    def per_share(terminal,stake):
        return np.maximum(0,explicit+terminal*discount_end+(non_jv+stake)*initial_discount+equity_issuance_pv)/shares

    pairs = ((original_terminal,book_stake),(continuity_terminal,book_stake),(original_terminal,earnings_stake),
             (continuity_terminal,earnings_stake),(gradual_terminal,earnings_stake))
    result = {key:per_share(*pair) for key,pair in zip(mc.SPECIFICATIONS,pairs)}
    valuation_anchors = {"continuity_earnings":result[REFERENCE],"gradual_earnings":result[mc.SPECIFICATIONS[4]],
                        "strong_earnings":per_share(strong_terminal,earnings_stake)}
    return result,valuation_anchors,shares,credit_spread


def recovery_analysis(out, paths, values, shares, u, years):
    n = len(shares)
    gap = paths["funding_gap"].max(axis=1)>1e-6
    negative = paths["liquidity"].min(axis=1)<-1e-6
    hard = paths["hard_cash_requirement"].max(axis=1)
    pressure = paths["contractual_pressure"].max(axis=1)>1e-6
    actual = hard>1e-6
    assert not np.any(actual & ~gap) and np.array_equal(actual,negative)
    funding = []
    for i,year in enumerate(years):
        for name, vec in (("unresolved_cash_floor",paths["funding_gap"]),("negative_spendable_cash",-paths["spendable_cash"]),
                          ("negative_cash_plus_securities_and_undrawn_line",-paths["liquidity"]),
                          ("hard_financing_need_after_modeled_capacity",paths["hard_cash_requirement"]),
                          ("annual_contractual_payment_pressure_proxy",paths["contractual_pressure"])):
            event = vec[:,:i+1].max(axis=1)>1e-6
            funding.append(dict(year=year,event=name,paths=int(event.sum()),probability=event.mean(),
                                probability_mcse=np.sqrt(event.mean()*(1-event.mean())/n),
                                p95_peak_eurm=np.quantile(np.maximum(0,vec[:,:i+1].max(axis=1)),.95)))
    mc.save_table(out,"funding_thresholds",pd.DataFrame(funding))
    summary = []
    for model,x in values.items():
        # Scenario overlay to fund one peak shortfall; 50% discount to conditional legacy value.
        pv_need = np.max(paths["hard_cash_requirement"]/(1.12**np.arange(1,6)),axis=1)
        viable = actual & (hard<=5_000) & (x>0)
        equity = x*shares
        dilution = np.divide(pv_need,.5*equity,out=np.zeros(n),where=equity>0)
        rescued = np.where(actual,np.where(viable,(equity+pv_need)/(1+dilution)/shares,0),x)
        options = {"operating_value":x,"hard_shortfall_zero_recovery":np.where(actual,0,x),
                   "hard_shortfall_25pct_value_retained":np.where(actual,.25*x,x),"hard_shortfall_rescue_up_to_5bn":rescued}
        for label,y in options.items():
            summary.append(dict(specification=model,treatment=label,fraction_above_reference=np.mean(y>u["spot"]),
                                fraction_zero=np.mean(y==0),cash_floor_breach_frequency=gap.mean(),
                                hard_requirement_frequency=actual.mean(),contractual_pressure_frequency=pressure.mean(),
                                rescue_eligible_given_hard=np.mean(viable[actual]) if actual.any() else 0,
                                hard_paths=int(actual.sum()),mean_value_given_hard=np.mean(y[actual]) if actual.any() else np.nan,
                                zero_fraction_given_hard=np.mean(y[actual]==0) if actual.any() else np.nan,
                                **summarize(y)))
    mc.save_table(out,"valuation_and_recovery",pd.DataFrame(summary))


def pricing_grid(out, shape, a_old, v_old, extra, old_ctrl, cfg, apply, spot):
    zero = np.zeros((1,*shape))
    levels = np.linspace(0,.15,151)
    thresholds, grid = [],[]
    response = (("no_offset",0,1),("competitor_response",0,1.25),("incentive_offset",.25,1),
                ("competitor_and_incentives",.25,1.25))
    for label,offset,multiplier in response:
        for elasticity in ELASTICITIES:
            sub = []
            for listed in levels:
                effective = listed*(1-offset)
                original, old_values, reverse, _ = mc.simulate(zero,a_old,v_old,extra,old_ctrl,cfg,price_shift=effective,
                                                              demand_elasticity=elasticity,competitive_response=multiplier)
                paths, corrected, anchors = apply(original,reverse,zero)
                sub.append(dict(case=label,elasticity=elasticity,gross_price_increase=listed,net_price_increase=effective,
                                volume_2028_thousands=original["wholesale_thousands"][0,1],na_aoi_2028_eurm=paths["na_aoi"][0,1],
                                new_2028_ifcf_eurm=paths["industrial_fcf"][0,1],new_floor_gap_by_2031=paths["funding_gap"].max(),
                                upstream_continuity_earnings=old_values[REFERENCE][0],corrected_continuity_earnings=corrected[REFERENCE][0],
                                corrected_gradual_earnings=anchors["gradual_earnings"][0]))
            for model in ("upstream_continuity_earnings","corrected_continuity_earnings","corrected_gradual_earnings"):
                values = np.array([row[model] for row in sub])
                hits = np.flatnonzero(values>=spot)
                j = int(hits[0]) if len(hits) else -1
                crossing = float(np.interp(spot,values[j-1:j+1],levels[j-1:j+1])) if j>0 else (0 if j==0 else np.nan)
                thresholds.append(dict(case=label,elasticity=elasticity,specification=model,
                                       gross_break_even=crossing,net_break_even=crossing*(1-offset),
                                       peak_value_eur=values.max(),max_grid_price_increase=levels[-1],
                                       first_grid_ifcf_eurm=sub[j]["new_2028_ifcf_eurm"] if j>=0 else np.nan,
                                       first_grid_peak_floor_gap_eurm=sub[j]["new_floor_gap_by_2031"] if j>=0 else np.nan))
            grid.extend(sub)
    mc.save_table(out,"pricing_demand_grid",pd.DataFrame(grid))
    mc.save_table(out,"pricing_demand_break_even",pd.DataFrame(thresholds))
