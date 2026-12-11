# Validation and reproducibility

Public release 1.0.0 · Research cutoff December 10, 2026

| Check | Observed result |
| --- | --- |
| Environment | Isolated Windows x64 environment with Python 3.12.16 and the five direct dependencies pinned in `requirements.txt`. `pip check` reported no conflicts. |
| Tests | 10 passed, zero skipped. The suite checks correlation and persistence, probability atoms, scenario moments, wholesale arithmetic, financing limits, valuation anchors, adjusted-price input checks, EWMA chronology, bootstrap and loss tails. |
| Standard synthetic workflow | 20,000 continuous paths and 20,000 categorical resamples with seed 47281. The driver sensitivity reuses 7,500 continuous paths. |
| Accounting | The maximum absolute corrected zero-shock residual was `1.78e-15` in model units. The maximum upstream simulated accounting residual was `6.03e-12`. |
| Repeat run | 33 generated files matched byte for byte across two runs from different folders in the same Python environment. This includes 25 CSVs, seven figures and the JSON manifest. |
| Alternative inputs | The custom-anchor command completed a 1,000-path run from a copied fixture. The optional price diagnostics command completed with 330 generated closes. |
| Original research | Methods are reproduced with released synthetic inputs. The issuer-specific workbook results, private underwriting conclusions and empirical evidence require separate original inputs and are unavailable in this package. |

The clean environment used Matplotlib 3.11.2, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1 and statsmodels 0.15.0. Exact byte matching was checked on this environment. Different operating systems or rendering libraries may change image bytes and floating-point rounding.

Validation measures accounting and numerical correctness under the released inputs. It carries no inference about the real-world calibration of the event frequencies, valuation tails or loss forecasts.
