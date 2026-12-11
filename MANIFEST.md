# Release manifest

Research publication 2.0. This is the complete 57-file allowlist. Git history and remotes are managed in the existing checkout. Generated run directories and user-supplied inputs are outside the list.

| File | Purpose |
| --- | --- |
| `.gitattributes` | Preserves the hashed synthetic inputs and config on checkout |
| `.gitignore` | Keeps local inputs, runs, workbooks, environments and caches out of Git |
| `README.md` | Research overview and reproduction commands |
| `requirements.txt` | Pinned direct runtime dependencies |
| `CHANGELOG.md` | Research release history |
| `MANIFEST.md` | Complete publication allowlist |
| `PUBLICATION_READINESS.md` | Release decisions, security and excluded material |
| `config/simulation_parameters.json` | Synthetic shock settings and draw counts |
| `data/INPUTS.md` | Portable input schema, units and signs |
| `data/synthetic_anchors.json` | Invented operating and financing anchors |
| `data/adjusted_close_template.csv` | Header-only adjusted-price schema |
| `data/market_metadata.example.json` | Example market-data provenance fields |
| `data/issuer/industrial_cash_flow.csv` | Signed factual fields from two public issuer filings |
| `data/issuer/ram1500_inputs.csv` | Selected issuer sales counts, retail growth and sources |
| `data/issuer/ram1500_bounds.csv` | Derived exact integer sales-channel bounds |
| `data/synthetic/annual_cash_risk.csv` | Annual synthetic cash-flow and issuance frequencies |
| `data/synthetic/cash_flow_and_operating_distributions.csv` | Synthetic financial statistics and quantiles |
| `data/synthetic/conditional_driver_sensitivity.csv` | Paired synthetic driver sensitivities |
| `data/synthetic/convergence.csv` | Synthetic nested draws and sampling errors |
| `data/synthetic/deterministic_scenarios.csv` | Synthetic single-path cases and categorical counts |
| `data/synthetic/funding_capacity_sensitivity.csv` | Synthetic alternative funding assumptions |
| `data/synthetic/funding_thresholds.csv` | Synthetic annual funding events |
| `data/synthetic/pricing_demand_break_even.csv` | Synthetic price-elasticity grid crossings |
| `data/synthetic/run_manifest.json` | Runtime, input hashes and checks for the released synthetic run |
| `data/synthetic/valuation_and_recovery.csv` | Synthetic valuation and funding overlay statistics |
| `figures/README.md` | Figure index and provenance |
| `figures/issuer_research/industrial_cash_flow_bridge.png` | Public 9M 2026 industrial cash-flow bridge |
| `figures/issuer_research/ram1500_nonretail_bounds.png` | Derived U.S. Ram 1500 non-retail bounds |
| `figures/issuer_research/ram1500_retail_total.png` | Public retail and total sales growth |
| `figures/synthetic/industrial_fcf_fan.png` | Synthetic industrial cash-flow quantiles |
| `figures/synthetic/conditional_equity_value_cdf.png` | Synthetic conditional value CDF |
| `figures/synthetic/driver_sensitivity.png` | Synthetic conditional RMS driver comparisons |
| `figures/synthetic/funding_sensitivity.png` | Synthetic funding frequencies |
| `figures/synthetic/pricing_demand.png` | Synthetic pricing and elasticity |
| `figures/synthetic/scenario_analysis.png` | Synthetic scenario cash and value |
| `figures/synthetic/valuation_specifications.png` | Synthetic valuation mean, median and quantile ranges |
| `research/EMPIRICAL_EVIDENCE.md` | Retail and non-retail decomposition |
| `research/FINANCIAL_ANALYSIS.md` | Operating-to-equity bridge and historical issuer cash |
| `research/INVESTMENT_THESIS.md` | Turnaround hypothesis, competing cases and tests |
| `research/LIMITATIONS.md` | Empirical, structural, financing and trading limits |
| `research/METHODOLOGY.md` | Research methodology navigation |
| `research/MODEL_ARCHITECTURE.md` | Compact financial and software architecture |
| `research/MODEL_EVOLUTION.md` | Adversarial review and research changes |
| `research/MONTE_CARLO_METHODOLOGY.md` | Implemented operating, dependence and financing methods |
| `research/MONTE_CARLO_RESULTS.md` | Cleared result scope and synthetic output interpretation |
| `research/SOURCES.csv` | Issuer disclosure dates and links |
| `research/VALIDATION.md` | Private check provenance and executed public verification |
| `research/VALUATION_ANALYSIS.md` | Cash continuity, claims, option-like payoff and uncertainty |
| `stellantis_research/__init__.py` | Simulation software version |
| `stellantis_research/__main__.py` | Standalone simulation runner |
| `stellantis_research/exhibits.py` | Simulation sensitivity figures |
| `stellantis_research/fundamental.py` | Correlated operating paths and path accounting |
| `stellantis_research/inputs.py` | Portable input parser and validation |
| `stellantis_research/market_validation.py` | Optional adjusted-price diagnostics |
| `stellantis_research/underwriting.py` | Phase VI funding, re-anchoring, valuation and scenarios |
| `tests/test_research.py` | Retained accounting and numerical tests |
| `tools/build_research_exhibits.py` | Exact channel bounds, issuer cash checks and research figures |
