# Validation and reproducibility

Research cutoff December 10, 2026 · Research publication 2.0 · Simulation software 1.0.0

## Historical private validation

| Stage | Recorded checks |
| --- | --- |
| Initial private benchmark and fundamental study | The discrete and continuous experiments ran at 100,000 draws each. The original validation logged 24 deterministic identity checks, six zero-shock operating tie-outs and 14 financing and cash checks. A second run produced identical hashes for the 28 fundamental outputs. |
| Corrected Phase VI anchors | Corrected annual cash, financing, share and valuation anchors were reconciled to the Python zero-shock configuration. The saved maximum difference was `3.64e-12` in the respective model units. |
| Final workbook alignment | Native Excel recorded zero formula errors and no numeric drift in the saved evidence-off baseline. A signed synthetic volume test and a test with incomplete evidence fields checked that the switch gated the forecast as intended. The existing private 100,000-path results were carried forward without a new simulation. |

These are recorded historical checks reviewed from the private workbook and validation outputs. The private inputs and numerical underwriting outputs are outside the public package.

## Public checks executed for V2.0

| Check | Observed result |
| --- | --- |
| Dependencies and tests | Windows x64, Python 3.12.16. `pip check` found no conflicts. All 10 retained tests passed without skips. |
| Continuous and categorical simulation | Re-executed 20,000 synthetic paths and 20,000 scenario resamples from the release directory. All 33 output files matched the previously verified demo byte for byte in the same environment. |
| Synthetic financial identities | Maximum absolute corrected zero-shock residual `1.78e-15` and upstream path accounting residual `6.03e-12`, in model units. The 7,500-path driver subset and run hashes are recorded in the manifest. |
| Public issuer arithmetic | Four Ram 1500 sourced comparisons matched an independent integer calculation. The solver also matched direct enumeration on 2,028 small feasible and infeasible examples. Four historical financial bridges reconciled exactly to reported totals in €m. |
| Public chart and data reproduction | Two exhibit runs produced byte-identical bounds CSVs, three sourced figures and one synthetic valuation comparison. |
| Issuer stochastic experiment | No public-source issuer forecast or stochastic run was constructed. |

The commands and data use relative or repository-resolved paths. Git preserves LF for the two hashed inputs. The same environment was used to compare file hashes. Other platforms and font or rendering versions may change image bytes and floating-point rounding.

[Synthetic run manifest](../data/synthetic/run_manifest.json) · [Source register](SOURCES.csv) · [Reproduction commands](../README.md#reproduce-the-research) · [Research limitations](LIMITATIONS.md)
