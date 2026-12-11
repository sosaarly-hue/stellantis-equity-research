# Stellantis: The Hidden Economics of Market Share Recovery

**Fundamental equity research and probabilistic investment underwriting**

Research cutoff · December 10, 2026

I initially approached Stellantis as a conventional turnaround. Leadership changes, cost reductions, renewed products and recovered market share could restore margins. The investigation shifted the focus to how consumer demand, incentives, foreign exchange, dealer economics, credit and reinvestment interact. The central question became whether commercial recovery could generate sustainable economic returns for common shareholders.

## What the public evidence shows

- **The sales channel matters.** U.S. Ram 1500 total sales grew by 32,301 units in Q3 2026. The issuer disclosed 42% retail growth, but no retail volume. Exact integer bounds imply that at least **13,453** additional units were non-retail under the stated rounding convention. In Q2 2025 the same method leaves the direction of non-retail change unresolved. [Evidence, source links and code](research/EMPIRICAL_EVIDENCE.md)
- **Cash-flow quality matters.** Stellantis reported industrial free cash flow of **−€4.93bn in 9M 2026**, compared with **−€7.31bn** a year earlier. Lower industrial investment, including capitalized development and related payables, accounted for **€2.20bn** of the €2.38bn improvement. Consolidated cash, industrial cash and cash available to common equity each answer a different question. [Financial reconciliation](research/FINANCIAL_ANALYSIS.md)
- **A bearish operating view does not settle a short decision.** A recovery tail, financing optionality, entry price, borrow and timing can make avoiding a long and initiating a short different decisions. The historical private trade conclusion and company-specific valuation outputs are outside this release. [Investment thesis](research/INVESTMENT_THESIS.md)

![Feasible changes in U.S. Ram 1500 non-retail sales, by quarter](figures/issuer_research/ram1500_nonretail_bounds.png)

## Research architecture

The original research developed an integer-feasible sales-channel decomposition, a financial bridge from demand to common equity, and correlated Monte Carlo underwriting with explicit financing constraints. Industry demand, share, dealer inventory, net pricing and mix flow into operating income, working capital and reinvestment. The resulting cash paths are tested against debt rollover, line access, equity capacity and dilution.

The original 100,000-path study compared discrete cases with continuous paths driven by 13 correlated, persistent shocks. The corrected Phase VI approach re-anchored operating deviations and reran cash funding. Alternative terminal and investee treatments separate structural valuation risk from dispersion within a single model. The public 20,000-path run reproduces the methods using invented inputs. The public issuer analysis uses dated source facts and contains no issuer-specific forecast baseline.

| Research | Read |
| --- | --- |
| Economic hypothesis and falsifiers | [Investment thesis](research/INVESTMENT_THESIS.md) |
| Demand evidence and cash conversion | [Empirical evidence](research/EMPIRICAL_EVIDENCE.md) · [Financial analysis](research/FINANCIAL_ANALYSIS.md) |
| Equations, funding and distributions | [Monte Carlo methodology](research/MONTE_CARLO_METHODOLOGY.md) · [Numerical results](research/MONTE_CARLO_RESULTS.md) |
| Valuation and adversarial review | [Valuation analysis](research/VALUATION_ANALYSIS.md) · [Model evolution](research/MODEL_EVOLUTION.md) |
| Verification and sources | [Validation](research/VALIDATION.md) · [Limitations](research/LIMITATIONS.md) · [Source register](research/SOURCES.csv) |
| Exhibits | [Issuer and synthetic figure index](figures/README.md) |

Ten retained tests check numerical and accounting behavior. Selective sales disclosure leaves retail-to-wholesale transmission unidentified. Financing is modeled annually, and event frequencies depend on assumed scenarios and access to capital. The project provides independent portfolio research and software demonstrations. It is unaffiliated with Stellantis and offers no investment recommendation.

## Reproduce the research

Use Python 3.12 from the repository root. Create and activate an isolated environment.

```sh
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
```

On Windows PowerShell, run `.\.venv\Scripts\Activate.ps1` or use `.\.venv\Scripts\python.exe` in place of `python`.

```sh
python -m pip install -r requirements.txt
python -m pip check
python -m unittest discover -s tests -v
python -m stellantis_research --inputs data/synthetic_anchors.json --config config/simulation_parameters.json --out runs/synthetic
python tools/build_research_exhibits.py --out runs/research-exhibits
```

Both output directories must be new. The first workflow rebuilds the full synthetic run. The second computes the issuer sales bounds, checks the issuer cash-flow bridges and draws the research charts from the released source facts and synthetic valuation aggregate. [Input contract](data/INPUTS.md) · [Publication manifest](MANIFEST.md) · [Changelog](CHANGELOG.md)
