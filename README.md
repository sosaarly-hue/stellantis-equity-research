# Stellantis equity research

Fundamental equity underwriting with correlated Monte Carlo financial simulations. The research asks how much of a sustained recovery in North American wholesale shipments and manufacturer net pricing would reach industrial free cash flow after reinvestment and financing needs.

The release includes a reproducible demonstration using an invented automaker. The operating anchors, scenario weights, driver settings and reference price are synthetic. The outputs are illustrative and support no conclusion about Stellantis equity.

## Method

The model combines four weighted operating scenarios with five-year continuous paths driven by 13 correlated, persistent shocks. A financial bridge links demand, market share, pricing and dealer stock to wholesale shipments, earnings and cash flow. The Phase VI layer transfers simulated deviations to a revised set of financial anchors and reruns funding and valuation. Alternative terminal cash-flow and investee treatments show how valuation depends on those assumptions.

| Location | Contents |
| --- | --- |
| `stellantis_research/` | Operating simulation, Phase VI underwriting, scenario analysis, figures and separate market-risk diagnostics |
| `config/` and `data/` | Run settings, a complete synthetic input fixture and schema guidance |
| `tests/` | Accounting, conditional shock, scenario and market-risk tests |
| `research/` | Methodology, model architecture, sources and validation results |
| `figures/` | Preview charts from the released synthetic run |

## Reproduce the demonstration

Use Python 3.12. Create and activate an isolated environment from the repository root.

```sh
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` or substitute `.\.venv\Scripts\python.exe` for `python` in the commands below.

```sh
python -m pip install -r requirements.txt
python -m pip check
python -m unittest discover -s tests -v
python -m stellantis_research --inputs data/synthetic_anchors.json --config config/simulation_parameters.json --out runs/synthetic
```

The output directory must be new. The standard run generates 20,000 paths, including cash-flow distributions, valuation CDFs, scenario results, funding and pricing sensitivities, and a run manifest. [Input guide](data/INPUTS.md)

## Selected synthetic results

| Metric | Demonstration output |
| --- | ---: |
| 2028 industrial free cash flow, median | −€1.12bn |
| 2028 industrial free cash flow, P5–P95 | −€4.76bn to +€2.54bn |
| Continuity valuation with earnings-based stakes, median | €4.28 per share |
| Cash-floor breach through 2031, central funding | 38.55% of paths |
| Hard funding need through 2031, central funding | 6.92% of paths |

![Synthetic industrial free cash flow quantiles by year](figures/industrial_fcf_fan.png)

[Equity valuation CDF](figures/conditional_equity_value_cdf.png) · [Scenario analysis](figures/scenario_analysis.png) · [Driver sensitivity](figures/driver_sensitivity.png) · [Funding sensitivity](figures/funding_sensitivity.png) · [Pricing and demand](figures/pricing_demand.png)

## Data and limitations

The research cutoff is December 10, 2026. The source register links to issuer filings for context and financial definitions. The released inputs contain synthetic operating data and no extracted filing tables. Private workbook results require the original operating anchors and cannot be reproduced from this release. Tests verify accounting and numerical behavior. Shock distributions, elasticities, scenario weights and funding capacities are underwriting assumptions. Annual funding thresholds do not establish default probabilities. The separate adjusted-price diagnostics require a supplied history and produce risk benchmarks rather than stock-price forecasts. [Sources](research/SOURCES.csv) · [Validation](research/VALIDATION.md)

This portfolio project provides research and software demonstrations for informational purposes. It is unaffiliated with Stellantis and provides no investment recommendation.
