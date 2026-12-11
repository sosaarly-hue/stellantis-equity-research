# Release manifest

This is the complete allowlist for publication. The run directories and local inputs described in the README and input guide are generated or supplied locally.

| File | Purpose |
| --- | --- |
| `.gitignore` | Ignore local inputs, runs, workbooks, environments and caches |
| `README.md` | Portfolio overview, install and reproduction instructions, selected synthetic results |
| `requirements.txt` | Pinned direct runtime dependencies |
| `MANIFEST.md` | Complete publication allowlist |
| `PUBLICATION_READINESS.md` | Release status, security review, excluded material and licensing |
| `config/simulation_parameters.json` | Synthetic shock settings, draw counts and risk diagnostic settings |
| `data/INPUTS.md` | Input schema, units, signs and instructions for supplying data |
| `data/synthetic_anchors.json` | Complete invented operating, financial, scenario and valuation inputs |
| `data/adjusted_close_template.csv` | Header-only adjusted-price CSV template |
| `data/market_metadata.example.json` | Example market-data provenance fields |
| `figures/industrial_fcf_fan.png` | Industrial free cash flow quantiles |
| `figures/conditional_equity_value_cdf.png` | Conditional valuation distributions |
| `figures/driver_sensitivity.png` | Conditional RMS driver sensitivities |
| `figures/scenario_analysis.png` | Discrete cash flow and valuation outcomes |
| `figures/funding_sensitivity.png` | Funding capacity stress outcomes |
| `figures/pricing_demand.png` | Pricing and demand elasticity grid |
| `research/METHODOLOGY.md` | Research question, simulation design, provenance and interpretation |
| `research/MODEL_ARCHITECTURE.md` | Operating, cash flow, financing and valuation bridges |
| `research/SOURCES.csv` | SEC links and scope of the source disclosures |
| `research/VALIDATION.md` | Executed checks and reproducibility results |
| `stellantis_research/__init__.py` | Release version |
| `stellantis_research/__main__.py` | Standalone simulation and exhibit runner |
| `stellantis_research/exhibits.py` | Additional scenario, driver, funding and pricing charts |
| `stellantis_research/fundamental.py` | Correlated operating paths, path accounting, sensitivity and DCF |
| `stellantis_research/inputs.py` | Portable input reader and validation |
| `stellantis_research/market_validation.py` | Optional adjusted-price risk diagnostics |
| `stellantis_research/underwriting.py` | Phase VI re-anchoring, funding, valuation and discrete scenarios |
| `tests/test_research.py` | Numerical, accounting and statistical validation tests |
