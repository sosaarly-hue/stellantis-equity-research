"""Draw supplemental figures from the generated underwriting tables."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from .fundamental import chart_style


def write_sensitivity_figures(out, label, second_year, spot):
    chart_style()
    blue, orange, gray = "#176C8C", "#A6482D", "#334155"

    def save(fig, name):
        fig.supxlabel(label, fontsize=9, x=0.02, ha="left")
        fig.savefig(out / f"{name}.png", facecolor="white")
        plt.close(fig)

    driver = pd.read_csv(out / "conditional_driver_sensitivity.csv").head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.barh(driver.driver.str.replace("_", " "), driver.rms_change_eur, color=blue)
    ax.set(title="Sensitivity to operating and financing drivers", xlabel="Paired RMS change in equity value (€ per share)")
    save(fig, "driver_sensitivity")

    scenario = pd.read_csv(out / "deterministic_scenarios.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.5), layout="constrained", sharex=True)
    ticks = [f"{name}\n{weight:.0%} prior" for name, weight in zip(scenario.scenario, scenario.weight)]
    axes[0].bar(ticks, scenario.ifcf_year_2 / 1000, color=np.where(scenario.ifcf_year_2 < 0, orange, blue))
    axes[0].axhline(0, color=gray, lw=0.8)
    axes[0].set(title=f"{second_year} industrial free cash flow", ylabel="€bn")
    axes[1].bar(ticks, scenario.continuity_earnings, color=blue)
    axes[1].axhline(spot, color=gray, lw=0.8, ls="--", label="Input reference price")
    axes[1].set(title="Continuity valuation", ylabel="€ per share")
    axes[1].legend(frameon=False, loc="upper left", fontsize=8)
    save(fig, "scenario_analysis")

    funding = pd.read_csv(out / "funding_capacity_sensitivity.csv")
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    x = np.arange(len(funding))
    ax.bar(x - 0.18, funding.cash_floor_breach, 0.36, label="Cash floor breach", color=blue)
    ax.bar(x + 0.18, funding.hard_cash_need, 0.36, label="Hard funding need", color=orange)
    ax.set(title="Financing capacity sensitivity", ylabel="Share of simulated paths", xticks=x, xticklabels=funding.scenario)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False)
    save(fig, "funding_sensitivity")

    pricing = pd.read_csv(out / "pricing_demand_grid.csv")
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for elasticity, color in zip((0, 1, 2, 3), (blue, "#12735E", "#634D93", orange)):
        rows = pricing[(pricing.case == "no_offset") & (pricing.elasticity == elasticity)]
        ax.plot(rows.gross_price_increase, rows.corrected_continuity_earnings, label=f"Elasticity {elasticity}", color=color)
    ax.axhline(spot, color=gray, lw=0.8, ls="--", label="Input reference price")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set(title="Pricing and demand sensitivity", xlabel="Persistent net price increase", ylabel="Continuity value (€ per share)")
    ax.legend(frameon=False, ncol=2)
    save(fig, "pricing_demand")
