"""Rebuild the public-source exhibits and synthetic valuation comparison."""

import argparse
import csv
from fractions import Fraction
from math import ceil, floor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLUE, TEAL, RED, INK = "#204B73", "#168679", "#AA4939", "#23364B"
CASH_FIELDS = (
    "consolidated_cfo_eurm", "remove_financial_services_eurm", "industrial_investment_eurm",
    "disposals_other_eurm", "investee_equity_minor_acquisitions_eurm", "pension_adjustment_eurm",
)


def sales_bounds(total0, total1, growth_pct):
    """Return exact extrema over integer retail pairs under two closed half-point endpoints."""
    growth = Fraction(growth_pct, 100)
    half_point = Fraction(1, 200)
    retail_min, retail_max = total1 + 1, -total0 - 1
    feasible = 0
    for retail0 in range(1, total0 + 1):
        lower = max(0, ceil((1 + growth - half_point) * retail0))
        upper = min(total1, floor((1 + growth + half_point) * retail0))
        if lower <= upper:
            retail_min = min(retail_min, lower - retail0)
            retail_max = max(retail_max, upper - retail0)
            feasible += upper - lower + 1
    if not feasible:
        raise ValueError("No integer retail counts match the disclosed inputs")
    return retail_min, retail_max, total1 - total0 - retail_max, total1 - total0 - retail_min, feasible


def build_bounds():
    with (ROOT / "data/issuer/ram1500_inputs.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    results = []
    for row in rows:
        total0, total1, growth = (int(row[key]) for key in
                                  ("total_prior", "total_current", "reported_retail_growth_pct"))
        result = sales_bounds(total0, total1, growth)
        results.append({
            **row, "total_prior": total0, "total_current": total1, "reported_retail_growth_pct": growth,
            "total_change_units": total1 - total0, "total_change_pct": 100 * (total1 - total0) / total0,
            **dict(zip(("retail_min_units", "retail_max_units", "nonretail_min_units", "nonretail_max_units",
                        "feasible_retail_pairs"), result)),
        })
    return pd.DataFrame(results)


def save(fig, path, source):
    fig.supxlabel(source, fontsize=9, color=INK, x=.02, ha="left")
    fig.savefig(path, dpi=210, facecolor="white")
    plt.close(fig)


def plot_sales(bounds, out):
    x = np.arange(len(bounds))
    fig, ax = plt.subplots(figsize=(8.5, 4.6), layout="constrained")
    retail_bars = ax.bar(x - .18, bounds.reported_retail_growth_pct, .36, color=TEAL, label="Retail, reported")
    total_bars = ax.bar(x + .18, bounds.total_change_pct, .36, color=BLUE, label="Total, calculated from units")
    ax.bar_label(retail_bars, fmt="%+.0f%%", padding=4, fontsize=9)
    ax.bar_label(total_bars, fmt="%+.1f%%", padding=4, fontsize=9)
    ax.axhline(0, lw=.9, color=INK)
    ax.set(title="U.S. Ram 1500 retail and total sales", ylabel="Year-over-year growth (%)",
           xticks=x, xticklabels=bounds.period)
    ax.margins(y=.15)
    ax.legend(frameon=False, loc="upper left")
    save(fig, out / "ram1500_retail_total.png", "Source: Stellantis U.S. sales releases · US25Q1, US25Q2, US26Q2, US26Q3")

    fig, ax = plt.subplots(figsize=(9, 4.9), layout="constrained")
    for i, row in enumerate(bounds.itertuples()):
        low, high = row.nonretail_min_units / 1_000, row.nonretail_max_units / 1_000
        color = TEAL if low > 0 else RED if high < 0 else BLUE
        ax.vlines(i, low, high, lw=4, color=color)
        ax.scatter([i, i], [low, high], color=color, s=32)
        ax.annotate(f"{high:+.2f}", (i, high), xytext=(8, 0), textcoords="offset points", va="center")
        ax.annotate(f"{low:+.2f}", (i, low), xytext=(-8, 0), textcoords="offset points", va="center", ha="right")
    ax.axhline(0, lw=.9, color=INK, ls="--")
    ax.set(title="Feasible change in U.S. Ram 1500 non-retail sales",
           ylabel="Year-over-year change (thousand vehicles)", xticks=x, xticklabels=bounds.period,
           xlim=(-.45, len(bounds) - .47))
    save(fig, out / "ram1500_nonretail_bounds.png",
         "Source: Stellantis U.S. sales releases · feasible integer bounds, ±0.5 percentage point retail rounding")


def plot_cash_flow(out):
    cash = pd.read_csv(ROOT / "data/issuer/industrial_cash_flow.csv")
    if not cash[list(CASH_FIELDS)].sum(axis=1).eq(cash.reported_industrial_fcf_eurm).all():
        raise ArithmeticError("A reported industrial cash-flow bridge does not reconcile")
    row = cash.loc[cash.period.eq("9M 2026")].iloc[0]
    steps = row[list(CASH_FIELDS)].to_numpy(dtype=float) / 1_000
    ends = np.cumsum(steps)
    starts = np.r_[0, ends[:-1]]
    labels = ["Consolidated\nCFO", "Remove captive\nservices cash", "Industrial\ninvestment",
              "Disposals\nand other", "JV and minor\ninvestments", "Pension\nadjustment", "Industrial\nFCF"]
    fig, ax = plt.subplots(figsize=(10.2, 5.0), layout="constrained")
    ax.bar(np.arange(len(steps)), steps, bottom=starts, width=.65, color=[BLUE] + list(np.where(steps[1:] >= 0, TEAL, RED)))
    ax.bar(len(steps), ends[-1], width=.65, color=BLUE)
    for i, end in enumerate(ends):
        ax.plot([i + .325, i + .675], [end, end], color=INK, alpha=.48, lw=.8)
    for i, (step, end) in enumerate(zip([*steps, ends[-1]], [*ends, ends[-1]])):
        ax.annotate(f"{step:+.2f}", (i, end), xytext=(0, 9 if step >= 0 else -13),
                    textcoords="offset points", ha="center", color=INK)
    ax.axhline(0, lw=.9, color=INK)
    ax.set(title="Stellantis industrial free cash flow reconciliation · 9M 2026",
           ylabel="€bn", xticks=np.arange(len(labels)), xticklabels=labels, ylim=(-8, 1.5))
    save(fig, out / "industrial_cash_flow_bridge.png",
         "Source: Stellantis Q3 2026 interim report · SEC02 · signed reconciliation from consolidated operating cash")


def plot_valuation(out):
    data = pd.read_csv(ROOT / "data/synthetic/valuation_and_recovery.csv")
    rows = data.loc[data.treatment.eq("operating_value")]
    labels = {
        "normalized_terminal_book_stakes": "Normalized cash / book stakes",
        "cash_flow_continuity": "Continuity / book stakes",
        "earnings_based_stakes": "Normalized cash / earnings stakes",
        "continuity_and_earnings_stakes": "Continuity / earnings stakes",
        "gradual_convergence_and_earnings_stakes": "Gradual fade / earnings stakes",
    }
    y = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(9.2, 4.6), layout="constrained")
    ax.hlines(y, rows.p05, rows.p95, color=BLUE, lw=3, alpha=.65, label="5th–95th percentile")
    ax.scatter(rows.p50, y + .06, color=BLUE, label="Median", zorder=4)
    ax.scatter(rows["mean"], y - .06, color=TEAL, marker="D", label="Mean", zorder=4)
    ax.set(title="Conditional equity by valuation specification", xlabel="Illustrative € per share",
           yticks=y, yticklabels=rows.specification.map(labels), ylim=(len(rows) - .4, -.8))
    ax.legend(frameon=False, ncol=3, loc="lower right")
    save(fig, out / "valuation_specifications.png",
         "Source: released 20,000-path synthetic run · shared paths across methods · operating continuation treatment")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New exhibit directory")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "axes.grid": True, "axes.axisbelow": True,
                         "grid.color": "#E2E8EE", "axes.labelcolor": INK, "text.color": INK})
    bounds = build_bounds()
    bounds.to_csv(args.out / "ram1500_bounds.csv", index=False, float_format="%.8f")
    plot_sales(bounds, args.out)
    plot_cash_flow(args.out)
    plot_valuation(args.out)
    print("Reconciled four reported cash-flow bridges and computed four exact integer bounds.")


if __name__ == "__main__":
    main()
