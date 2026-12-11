# Valuation analysis

## Industrial value and senior claims

Industrial enterprise value is the present value of explicit unlevered industrial cash flows plus discounted terminal value. For path-specific discount rate $k$ and time index $t$, a simple year-end form is

$$EV=\sum_{t=1}^{T}\frac{FCFF_t}{(1+k)^t}+\frac{TV_T}{(1+k)^T}.$$

The implementation uses the supplied discount periods and credit-sensitive WACC bounds. It adds normalized industrial net cash and identifiable nonindustrial value, subtracts applicable hybrid, pension and noncontrolling claims, and incorporates financing proceeds and new shares under consistent perimeters. If $B$ denotes the net discounted bridge including modeled proceeds, and $S$ denotes diluted shares, conditional legacy-share value is $\max(0,EV+B)/S$. Captive equity is valued separately using distributions net of parent support and terminal cash after the additional capital requirement.

Earnings-based investee values use a sustainable profit proxy at the cost of equity. Distribution-based values use accessible cash under an explicitly stated payout policy. The private workbook tested both. The released software uses book-based or earnings-based investee values in its path comparison and tracks captive distributions separately. A JV investment can require annual cash contributions even while the ownership interest has positive value. Consolidating or capitalizing the same cash twice overstates common value.

## Terminal assumptions and reverse valuation

Continuity starts the perpetuity at $FCFF_T(1+g)$ and divides by $k-g$. Normalized terminal cash instead begins with long-run NOPAT less the reinvestment required for growth. The corrected gradual case fades from current cash needs toward a grounded RONIC-based requirement, with investee cash commitments retained. A fade can reveal how much value depends on unearned recovery assumptions beyond the explicit years. The reported structural comparisons share common operating paths and apply separate cash and investee conventions. [Structural sensitivity figure](../figures/synthetic/valuation_specifications.png)

For a target per-share value $P^*$ under continuity, let $d_T$ be the discount factor for terminal value and let $PV_{\rm explicit}$ be the explicit cash-flow value. The first terminal cash flow implied by the reference is

$$FCFF^*_{T+1}=\frac{(P^*S-PV_{\rm explicit}-B)(k-g)}{d_T}.$$

This reverses the value equation at a fixed bridge and discount rate. It identifies the cash hurdle the operating model must support. The code also solves a price-demand grid against a specified reference, including lost volume contribution, retained-unit pricing, utilization feedback and downstream cash and dilution. A first crossing in that grid depends on elasticity, manufacturer incentives and competitor response. [Pricing-demand figure](../figures/synthetic/pricing_demand.png) · [Released threshold table](../data/synthetic/pricing_demand_break_even.csv)

## Three sources of dispersion

1. **Within-model uncertainty** is the dispersion of value when operating and financing shocks vary within one specification. Quantiles, variance and tail frequencies describe that conditional distribution.
2. **Structural model uncertainty** is disagreement across plausible cash-flow definitions, funding behavior and terminal or investee treatments. The model has no defensible weights across these choices. A specification range is a sensitivity, with no confidence level.
3. **Monte Carlo sampling uncertainty** is the variation in an estimator from using finitely many independent paths. For a mean this scales roughly with $1/\sqrt n$ under the assumed law. More paths improve precision under the same specification.

The limited-liability floor and the upside tail can generate a mean well above the median. At a fixed share count and fixed claims, the equity payoff $\max(0,A)$ is convex in residual asset value $A$. A mean-preserving spread can increase its expected value, while downside cash flows increase financing stress. When rates, funding capacity and dilution also respond to shocks, the sign of the equity effect is conditional. A larger expected modeled equity value can coexist with weaker median outcomes and a greater liquidity need. [Synthetic distributions](MONTE_CARLO_RESULTS.md)

These intrinsic-value distributions support comparisons of assumptions. Forecasting future traded prices would also require a credible market dynamics and catalyst model, while trading expected returns would require execution, borrowing and holding-cost evidence. [Limitations](LIMITATIONS.md)
