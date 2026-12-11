"""Reproduce the fundamental equity underwriting workflow from portable anchors."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd

from . import __version__, fundamental as mc, underwriting as uw
from .exhibits import write_sensitivity_figures
from .inputs import CONFIG, FIXTURE, read_inputs


def run(input_path, config_path, out, draws=None):
    data = read_inputs(input_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    count = config["draws"] if draws is None else draws
    if count < 1_000:
        raise ValueError("Use at least 1,000 paths")
    years = data["years"]
    prior, prior_value = (data["upstream"][key] for key in ("annual", "valuation"))
    annual, revised_value = (data["corrected"][key] for key in ("annual", "valuation"))
    extra, controls, financing = (data[key] for key in ("volume_anchors", "controls", "financing"))
    cfg, seed = config["fundamental"], config["seed"]
    factors = list(cfg["factor_loadings"])
    shape = (len(years) - 1, len(factors))
    iid = np.random.default_rng(np.random.SeedSequence([seed, 1])).standard_normal((count, *shape))
    shocks = mc.persistent_shocks(iid, cfg)
    zero = np.zeros((1, *shape))
    origin, _, reverse_zero, _ = mc.simulate(zero, prior, prior_value, extra, controls, cfg)

    def apply(operating, reverse, z, finance=financing, limits=controls):
        paths = uw.transfer_cash_paths(operating, origin, annual, finance, limits, cfg, z)
        values, anchor, _, _ = uw.valuations(paths, reverse, reverse_zero, annual, revised_value,
                                            prior_value, limits, cfg, finance)
        return paths, values, anchor

    zero_paths, _, zero_values = apply(origin, reverse_zero, zero)
    targets = {
        "na_revenue": "na_revenue", "na_aoi": "na_aoi", "group_revenue": "group_revenue",
        "group_aoi": "group_aoi", "industrial_fcf": "industrial_fcf", "common_fcf": "common_fcf",
        "common_earnings": "common_earnings", "spendable_cash": "spendable",
        "unlevered_fcf": "unlevered_fcf", "net_cash": "net_financial_position",
        "funding_gap": "gap", "shares": "shares",
    }
    reconciliation = pd.DataFrame(
        [(metric, year, annual[field][j], zero_paths[metric][0, j - 1])
         for metric, field in targets.items() for j, year in enumerate(years[1:], 1)]
        + [(metric, years[0], data["zero_shock_valuation"][metric], float(value[0]))
           for metric, value in zero_values.items()],
        columns=["metric", "year", "input_anchor", "simulated_zero_shock"],
    )
    reconciliation["residual"] = reconciliation.simulated_zero_shock - reconciliation.input_anchor
    max_residual = float(reconciliation.residual.abs().max())
    if not np.isfinite(reconciliation.residual).all() or max_residual > 1e-6:
        raise ArithmeticError(reconciliation.loc[reconciliation.residual.abs().gt(1e-6)].to_string(index=False))

    out.mkdir(parents=True, exist_ok=False)
    mc.save_table(out, "zero_shock_reconciliation", reconciliation)
    scenarios = []
    for case in data["scenarios"]:
        z = np.zeros_like(zero)
        for driver, value in case["standardized_shocks"].items():
            z[:, :, factors.index(driver)] = value
        operating, _, reverse, _ = mc.simulate(z, prior, prior_value, extra, controls, cfg)
        paths, values, anchor = apply(operating, reverse, z)
        scenarios.append(dict(
            scenario=case["name"], weight=case["weight"], ifcf_year_1=paths["industrial_fcf"][0, 0],
            ifcf_year_2=paths["industrial_fcf"][0, 1], fcff_final_year=paths["unlevered_fcf"][0, -1],
            peak_floor_deficit=paths["funding_gap"].max(), peak_hard_need=paths["hard_cash_requirement"].max(),
            continuity_earnings=values[uw.REFERENCE][0], gradual_earnings=anchor["gradual_earnings"][0],
        ))
    uw.deterministic_distribution(pd.DataFrame(scenarios), seed, count, out)

    operating, upstream_values, reverse, audit = mc.simulate(shocks, prior, prior_value, extra, controls, cfg)
    paths, values, specifications = apply(operating, reverse, shocks)
    uw.recovery_analysis(out, paths, values, paths["shares"][:, -1] + controls["awards"], financing, years[1:])

    funding = []
    for name, finance, limits in (
        ("Central", financing, controls),
        ("Tight credit", {**financing, "refinancing": min(0.55, financing["refinancing"]),
                          "bond_capacity": 0.55 * financing["bond_capacity"]},
         {**controls, "rcf_limit": 0.75 * controls["rcf_limit"]}),
        ("No new equity", {**financing, "equity_capacity": 0}, controls),
    ):
        stressed = paths if name == "Central" else uw.transfer_cash_paths(
            operating, origin, annual, finance, limits, cfg, shocks)
        funding.append(dict(scenario=name, paths=count, refinancing_anchor=finance["refinancing"],
                            bond_capacity=finance["bond_capacity"], rcf_limit=limits["rcf_limit"],
                            annual_equity_cap=finance["equity_capacity"],
                            cash_floor_breach=np.mean(stressed["funding_gap"].max(axis=1) > 1e-6),
                            hard_cash_need=np.mean(stressed["hard_cash_requirement"].max(axis=1) > 1e-6),
                            peak_hard_cash_need_p99=np.quantile(stressed["hard_cash_requirement"].max(axis=1), .99)))
    mc.save_table(out, "funding_capacity_sensitivity", pd.DataFrame(funding))
    mc.save_table(out, "valuation_specifications", pd.DataFrame([
        dict(specification=key, fraction_above_reference=np.mean(arr > financing["spot"]), **uw.summarize(arr))
        for key, arr in specifications.items()
    ]))
    mc.save_table(out, "cash_flow_and_operating_distributions", pd.DataFrame([
        dict(metric=key, year=year, **uw.summarize(paths[key][:, i]))
        for key in ("industrial_fcf", "cumulative_cash_burn", "unlevered_fcf", "na_aoi",
                    "group_aoi", "common_earnings", "net_cash")
        for i, year in enumerate(years[1:])
    ]))
    mc.save_table(out, "annual_cash_risk", pd.DataFrame([
        dict(year=year, negative_ifcf=np.mean(paths["industrial_fcf"][:, i] < 0),
             equity_issued_to_date=np.mean(paths["equity_raised"][:, :i + 1].sum(axis=1) > 1e-6))
        for i, year in enumerate(years[1:])
    ]))
    mc.save_table(out, "convergence", pd.DataFrame([
        dict(draws=size, cash_floor_breach=mc.event_summary(paths["funding_gap"][:size].max(axis=1) > 1e-6)[0],
             **uw.summarize(values[uw.REFERENCE][:size]))
        for size in sorted({min(count, n) for n in config["convergence_draws"]} | {count})
    ]))

    size = min(count, config["sensitivity_draws"])
    correlation = mc.correlation_matrix(cfg)
    ranking = []
    for i, factor in enumerate(factors):
        peers = np.arange(len(factors)) != i
        changed = shocks[:size].copy()
        changed[:, :, i] = changed[:, :, peers] @ np.linalg.solve(
            correlation[np.ix_(peers, peers)], correlation[peers, i])
        simulated, _, revised_reverse, _ = mc.simulate(changed, prior, prior_value, extra, controls, cfg)
        _, revalued, _ = apply(simulated, revised_reverse, changed)
        effect = revalued[uw.REFERENCE] - values[uw.REFERENCE][:size]
        ranking.append(dict(driver=factor, paths=size, rms_change_eur=np.sqrt(np.mean(effect ** 2)),
                            mean_change_eur=effect.mean()))
    mc.save_table(out, "conditional_driver_sensitivity", pd.DataFrame(ranking).sort_values("rms_change_eur", ascending=False))

    upstream = out / "upstream"
    upstream.mkdir()
    mc.write_path_results(upstream, operating, upstream_values, reverse, years[1:], financing["spot"], audit)
    mc.grouped_sensitivity(iid, shocks, upstream_values, prior, prior_value, extra, controls, cfg, financing["spot"], size, upstream)
    mc.break_even_price(upstream, shape, prior, prior_value, extra, controls, cfg, financing["spot"])
    uw.pricing_grid(out, shape, prior, prior_value, extra, controls, cfg, apply, financing["spot"])
    input_label = "Synthetic demonstration · illustrative inputs" if data["input_kind"] == "synthetic" else "User-supplied inputs"
    mc.plot_fundamentals(out, {**operating, **paths,
                         "group_earnings": paths["common_earnings"] + annual["nci_profit"][None, 1:] + controls["annual_coupon"],
                         "cumulative_burn": paths["cumulative_cash_burn"], "net_debt": -paths["net_cash"],
                         "shortfall": paths["funding_gap"]}, values, years[1:], financing["spot"], input_label)
    write_sensitivity_figures(out, input_label, years[2], financing["spot"])
    manifest = {
        "release": __version__, "input_kind": data["input_kind"], "research_cutoff": config["cutoff_date"],
        "years": years.tolist(), "seed": seed, "paths": count, "sensitivity_paths": size,
        "inputs_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "runtime": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "zero_shock_max_abs_residual": max_residual, "operating_path_max_abs_residual": max(audit.values()),
    }
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=FIXTURE)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--draws", type=int)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    manifest = run(args.inputs, args.config, args.out, args.draws)
    print(f"Completed {manifest['paths']:,} conditional paths ({manifest['input_kind']}).")


if __name__ == "__main__":
    main()
