# Financial model architecture

| Stage | Transmission |
| --- | --- |
| North American operations | Demand, share and elasticity change retail and fleet deliveries. Wholesale equals deliveries plus the change in dealer inventory. The model rolls inventory forward, prices eligible units, applies FX and adds contribution, savings and warranty effects to adjusted operating income (AOI). |
| Consolidated operations | Regional inputs feed group revenue and AOI. Industrial operations, investee earnings and financial services enter the group bridge separately. Common earnings include modeled taxes, noncontrolling interests and the hybrid coupon. |
| Cash flow | The industrial cash bridge applies the modeled tax and finance perimeter, working-capital movements, investment and warranty cash timing. Captive transfers and hybrids enter common cash flow. Industrial unlevered free cash flow feeds DCF. |
| Funding | Opening spendable cash and the common cash flow path fund maturities after refinancing and distributions. The model applies accessible revolver capacity, incremental bonds and capped equity issuance in sequence. Illustrative recovery overlays use peak residual liquidity needs and optional rescue financing. |
| Valuation | Explicit discounted cash flows are combined with terminal cash flows, an equity bridge, the chosen treatment of investee stakes and modeled dilution. Common value is floored at zero. Comparative specifications use the same operating paths. |

Phase VI applies the path deviation around the upstream zero-shock simulation to compatible revised operating anchors. It then recomputes annual cash, interest, debt, equity issuance and shares. This preserves the joint driver relationships locally. Changes to the revised Base can alter nonlinear tax, captive or operating behavior away from that Base, so large deviations need separate underwriting.

The unresolved cash-floor deficit measures spendable cash below the minimum operating cash input. The hard funding need is the residual deficit after modeled liquid securities and accessible undrawn credit. A separate annual proxy caps payment pressure at modeled obligations due. Actual covenants, intra-year cash requirements, priority and recovery evidence are outside the model.

The input contract keeps the upstream and revised financial perimeters explicit. The runner reconciles both the path accounting identities and the revised zero-shock values. [Input guide](../data/INPUTS.md) · [Validation](VALIDATION.md)
