# Research methodology

**Research cutoff** · December 10, 2026

**Model provenance** · Public release 1.0.0 retains the Phase V-B correlated operating engine and Phase VI cash-flow correction methodology developed in the V2 and V2.1 research iterations. It replaces the workbook readers with a versioned JSON input contract. The public run uses independently constructed synthetic annual anchors, financing assumptions and scenario weights. The source register links to public financial disclosures used to frame the research question and interpret industry reporting conventions. It contributes no observations to the demo. [Source register](SOURCES.csv)

## Economic hypothesis

North American retail and fleet demand can improve manufacturer wholesale shipments. Higher manufacturer net pricing and utilization can improve contribution, while incentives, pricing elasticity, dealer stock build, warranty and reinvestment can absorb the gain. The underwriting follows that chain through industrial cash flow, available funding and common equity.

## Scenario and continuous simulation

The four discrete cases specify standardized driver shifts and subjective weights. The exact mean and covariance use the weighted case outcomes. Weighted quantiles keep the probability mass at discrete outcomes. A seeded categorical resample checks the exact expectation against simulated frequencies. The continuous run centers on the financial Base path. It draws five annual innovations for 13 drivers and applies the same random draws across corrected valuation specifications.

The factor loading matrix $L$ gives innovation correlation $R = I + LL^\top - \operatorname{diag}(LL^\top)$. Shocks start in the stationary standard normal distribution and follow $z_t = \phi z_{t-1} + \sqrt{1-\phi^2}\,\epsilon_t$, with $\epsilon_t \sim N(0,R)$. The operating engine clips each standardized shock before applying its configured scale. Means, quantiles and event frequencies are conditional on the anchors and driver settings. Sample-size convergence and Monte Carlo standard errors describe numerical uncertainty under the chosen specification.

The driver ranking replaces one driver at a time with its conditional Gaussian mean given the correlated peers. It reports the paired RMS change in equity value. The price grid varies a persistent net price change and elasticity, using a volume multiplier of $(1 + \Delta p)^{-\eta m}$. Here $\eta$ is elasticity and $m$ is the competitive response multiplier. An incentive offset lowers the effective net increase before it reaches the operating engine. The grid tracks volume, AOI, cash flow and valuation.

## Interpretation and limits

In the synthetic example, 2028 median industrial cash flow is negative and the median continuity value falls below the invented reference price. The Bull case clears the reference, illustrating how improved operations can produce a meaningful equity tail despite near-term funding risk. Conditional equity distributions and scenario outcomes convey different assumptions. Their probabilities lack empirical calibration. Pricing and fundability inputs need issuer-specific validation before any company-level inference.

Optional adjusted-price diagnostics use a chronological holdout, overlapping-block bootstrap, EWMA and a conditional Student-t benchmark when history is sufficiently long. They require a separately sourced price series. Adjusted-close diagnostics have no role in the operating simulation.
