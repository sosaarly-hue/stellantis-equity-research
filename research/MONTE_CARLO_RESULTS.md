# Monte Carlo results

## Run provenance

| Research layer | Inputs and release status |
| --- | --- |
| Private original study | A 100,000-path discrete case resample and a 100,000-path Base-centered simulation used private financial anchors. Their numerical outcomes remain private. |
| Private corrected Phase VI | The final 100,000-path underwriting uses corrected financial anchors, a rerun of the annual financing bridge and alternative terminal and investee treatments. It is the relevant private benchmark. The provider and competitive case dependencies of its inputs have not been cleared for public release. |
| Public synthetic demonstration | A 20,000-path example using the released fictional anchors and parameters. All tables and conditional distributions below describe that example. |
| Public issuer evidence | Independently sourced sales facts and historical cash-flow bridges. No issuer-specific stochastic baseline was estimated or simulated for this release. |

## Synthetic industrial free cash flow

All levels and quantiles are in €bn. Variance is in €bn². Years label the illustrative forecast timeline.

| Year | Mean | SD | Variance | P5 | P25 | Median | P75 | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2027 | −1.97 | 2.23 | 4.97 | −5.62 | −3.49 | −1.96 | −0.45 | +1.64 |
| 2028 | −1.12 | 2.22 | 4.91 | −4.76 | −2.61 | −1.12 | +0.35 | +2.54 |
| 2029 | −0.41 | 2.22 | 4.93 | −4.06 | −1.89 | −0.39 | +1.05 | +3.26 |
| 2030 | +0.16 | 2.26 | 5.09 | −3.52 | −1.35 | +0.16 | +1.62 | +3.90 |
| 2031 | +0.57 | 2.29 | 5.24 | −3.19 | −0.96 | +0.54 | +2.06 | +4.38 |

From the first forecast year, mean cumulative industrial cash burn is €3.09bn through 2028 and €2.77bn through 2031. Cash burn is the negative of the cumulative cash flow. In 2028, industrial FCF is negative in 69.82% of paths. North American AOI has a €0.11bn median and a P5–P95 range of −€2.72bn to +€3.93bn. [Cash and operating distributions](../data/synthetic/cash_flow_and_operating_distributions.csv) · [Annual events](../data/synthetic/annual_cash_risk.csv)

![Synthetic industrial free cash flow fan](../figures/synthetic/industrial_fcf_fan.png)

## Synthetic funding outcomes through 2031

| Financing treatment | Operating cash floor breached | Hard funding need |
| --- | ---: | ---: |
| Central | 38.55% | 6.92% |
| Tight credit | 53.37% | 14.67% |
| No new equity | 38.99% | 7.06% |

Central-case spendable cash falls below zero in 9.12% of paths. After including modeled liquid securities and accessible unused credit, 6.92% retain a hard financing requirement. The difference illustrates why the cash floor, negative spendable cash and a hard requirement are distinct. None of these event definitions establishes which obligations would be missed in a restructuring. [Event definitions and annual paths](../data/synthetic/funding_thresholds.csv) · [Funding sensitivity](../data/synthetic/funding_capacity_sensitivity.csv) · [Funding figure](../figures/synthetic/funding_sensitivity.png)

## Synthetic conditional equity valuation

Values are in € per share. All five rows share the same operating paths and continuation treatment. The €6.25 reference is synthetic.

| Specification | Mean | Median | SD | P95 | Above reference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normalized cash, book stakes | 8.13 | 6.69 | 7.62 | 22.49 | 51.98% |
| Continuity, book stakes | 6.28 | 4.28 | 6.92 | 19.80 | 41.19% |
| Normalized cash, earnings stakes | 8.13 | 6.69 | 7.62 | 22.50 | 51.97% |
| Continuity, earnings stakes | 6.28 | 4.28 | 6.92 | 19.80 | 41.19% |
| Gradual fade, earnings stakes | 6.98 | 5.44 | 6.98 | 20.32 | 45.85% |

The continuity-and-earnings specification floors 30.67% of paths at zero. Mean value differs by €1.85 between the highest and lowest specification, while the continuity-and-earnings mean has a Monte Carlo standard error of €0.049 on 20,000 paths. That model's mean moved from €6.00 at 1,000 paths to €6.28 at 20,000 as the estimated standard error declined from €0.207. [Distribution and recovery treatment tables](../data/synthetic/valuation_and_recovery.csv) · [Run manifest](../data/synthetic/run_manifest.json) · [Convergence](../data/synthetic/convergence.csv)

![Synthetic conditional equity CDF](../figures/synthetic/conditional_equity_value_cdf.png)

## Synthetic pricing, driver and scenario comparisons

In the zero-shock pricing grid, continuity with earnings stakes crosses the invented price at a persistent 1.08% price increase when elasticity is zero, and at 1.39% with elasticity 2 and no offsets. With the modeled competitive response and incentive offset, the latter crossing rises to 1.99% gross. At elasticity 5 with both offsets, there is no crossing through a 15% gross increase. These thresholds come from a finite grid and interpolation.

The conditional driver test ranks pricing, Europe and working capital highest in the synthetic example, with paired RMS value changes of €2.69, €2.23 and €2.09 per share. In the four-case discrete comparison, the synthetic Base has −€1.00bn of second-year industrial FCF and €4.50 of continuity equity value. The corresponding Bull values are +€1.02bn and €14.10. These deterministic cases use explicitly specified shocks and subjective weights. [Pricing thresholds](../data/synthetic/pricing_demand_break_even.csv) · [Driver table](../data/synthetic/conditional_driver_sensitivity.csv) · [Scenario table](../data/synthetic/deterministic_scenarios.csv) · [Figure index](../figures/README.md)
