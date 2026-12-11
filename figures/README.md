# Research figures

## Stellantis issuer observations

| Figure | Data and methodology |
| --- | --- |
| [U.S. Ram 1500 retail and total sales growth](issuer_research/ram1500_retail_total.png) | Reported retail percentages and growth calculated from exact quarterly sales totals. [Issuer facts](../data/issuer/ram1500_inputs.csv) |
| [U.S. Ram 1500 non-retail bounds](issuer_research/ram1500_nonretail_bounds.png) | Exact integer-feasible extrema under conservative half-point rounding. [Bounds dataset](../data/issuer/ram1500_bounds.csv) |
| [9M 2026 industrial FCF bridge](issuer_research/industrial_cash_flow_bridge.png) | Signed steps from consolidated operating cash to issuer-reported industrial free cash flow. [Financial inputs](../data/issuer/industrial_cash_flow.csv) |

[Public source links and reporting periods](../research/SOURCES.csv)

## Synthetic underwriting

All seven figures in this section use the released invented anchors and 20,000-path run. The first six are reproduced by the fundamental runner. The last is from the released aggregated equity output and the exhibit builder. [Run manifest](../data/synthetic/run_manifest.json) · [Numerical results](../research/MONTE_CARLO_RESULTS.md)

| Figure | Method |
| --- | --- |
| [Industrial FCF fan](synthetic/industrial_fcf_fan.png) | Five years of marginal quantiles across continuous paths |
| [Conditional valuation CDF](synthetic/conditional_equity_value_cdf.png) | Five matched-path valuation specifications |
| [Driver sensitivity](synthetic/driver_sensitivity.png) | Conditional residual removal and paired RMS response |
| [Discrete scenario analysis](synthetic/scenario_analysis.png) | Four weighted standardized shock paths |
| [Funding sensitivity](synthetic/funding_sensitivity.png) | Cash-floor and hard-needs frequencies under alternative funding access |
| [Pricing and demand](synthetic/pricing_demand.png) | Persistent price sensitivity over selected elasticity choices |
| [Valuation specification comparison](synthetic/valuation_specifications.png) | Mean, median and P5–P95 ranges across five matched-path specifications |
