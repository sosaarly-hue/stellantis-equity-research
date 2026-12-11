# Input contract

`synthetic_anchors.json` is a complete version 1 example. All monetary balances and operating flows are in EUR millions, share counts in millions, vehicle counts in thousands, interest and margin inputs in decimals, and equity values in EUR per share. The first entry in each annual array is the opening fiscal year. The next five entries are forecast years in chronological order. Use finite numbers and retain every required field.

| Section | Required contents |
| --- | --- |
| `years`, `schema_version`, `input_kind` | Six consecutive fiscal years, version `1`, and either `synthetic` or `user_supplied` |
| `upstream.annual`, `upstream.valuation` | Operating, tax, cash, balance-sheet and valuation anchors for the original shock transmission |
| `corrected.annual`, `corrected.valuation` | Revised annual operating, financing and valuation anchors on a compatible financial perimeter |
| `volume_anchors` | Retail deliveries, fleet deliveries, change in dealer stock, wholesale shipments, currency conversion, and regional savings |
| `controls`, `financing` | Industry and share assumptions, unit contribution, taxes, spreads, funding caps, terminal assumptions and the EUR-per-share reference |
| `scenarios` | Named cases with weights summing to one and a map of standardized factor shocks. A scalar repeats across the forecast. A five-element array sets shocks by year. An omitted factor is zero. |
| `zero_shock_valuation` | Independently reconciled continuity, gradual fade and stronger fade value per share with earnings-valued investee stakes |

To run your own model, place a copy of the example and configuration under `local/`, set `input_kind` to `user_supplied`, and populate the fields with inputs you are authorized to use. This workflow requires no spreadsheet or external service. The financial fields accepted by the loader are defined in [inputs.py](../stellantis_research/inputs.py).

```sh
python -m stellantis_research --inputs local/anchors.json --config local/simulation_parameters.json --out runs/custom
```

Reconcile retail plus fleet plus dealer stock change to wholesale. Record maturities as negative outflows and distributions, hybrid coupons and financing capacity as positive magnitudes. Capex and development spend are positive inputs. Working capital cash flow equals opening inventory plus receivables less payables, minus the closing net balance. `share_2027` and `share_2028` and the two corresponding growth controls are legacy names for the first two forecast years. Within `factor_loadings`, retain the 13 driver names and three common loadings per driver. Keep one positive shock scale per driver.

Populate revised Base values using the intended funding policy and tie them to an independently calculated cash, debt and share roll-forward. The workflow halts on a corrected zero-shock residual above `1e-6` in the relevant model units. The check detects inconsistencies in the supplied anchors. It cannot establish that those anchors describe an issuer accurately.

## Optional adjusted-price diagnostics

Use an authorized CSV with the columns shown in [adjusted_close_template.csv](adjusted_close_template.csv) and create JSON metadata following [market_metadata.example.json](market_metadata.example.json). Supply daily EUR adjusted closing prices, the source URL and the adjustment convention. The diagnostics discard observations after the configuration cutoff and reject duplicate dates, weekends and nonpositive closes. At least 100 closing observations are required. An optional benchmark needs its own CSV and metadata.

```sh
python -m stellantis_research.market_validation --prices local/prices.csv --prices-metadata local/prices.json --out runs/market
```

Market-risk diagnostics are separate from fundamental valuation. No downloaded price observations are included.
