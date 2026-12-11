# Separating retail and non-retail sales

**Question.** When the issuer discloses total vehicle sales and rounded retail growth but omits retail counts, what does the disclosure identify about changes in non-retail sales?

## Data and scope

The public exhibit uses four U.S. Ram 1500 model-quarter comparisons with both a quarter-specific retail growth disclosure and exact current- and prior-year total sales. The total-sales tables label the matched light-duty pickup row “Ram LD PU.” Each comparison uses the same calendar quarter a year apart. Quarter-to-date totals were selected over year-to-date counts. The dates, source links and original disclosed percentages are recorded alongside the inputs. These are short factual extracts and original calculations. [Inputs](../data/issuer/ram1500_inputs.csv) · [Derived bounds](../data/issuer/ram1500_bounds.csv) · [Source register](SOURCES.csv)

Collection and source cross-checking were AI-assisted. The four public excerpts were matched to the issuer releases for this publication. Personal verification by the researcher has not been recorded. This is a selected nameplate exhibit, with no claim of representative coverage across brands, segments, geographies or quarters. Exclude a row if retail and total scopes may differ, if only year-to-date growth is available, if the report combines unmatched models or powertrains, or if numeric growth is ambiguous. One-sided phrases such as “more than” would require a strict inequality and a separate rule. The released calculations use numeric rounded figures only.

## Integer-feasible bounds

For each period $t$, let $T_t$ be total sales, $R_t$ retail and $N_t$ non-retail. Then $T_t=R_t+N_t$ and $\Delta N=\Delta T-\Delta R$. Let $g$ be the published growth as a decimal (42% is 0.42). Under nearest whole-percentage-point reporting with conservatively closed half-point endpoints,

$$g-0.005 \le \frac{R_1}{R_0}-1 \le g+0.005.$$

For a positive integer $r$ satisfying $1\le r\le T_0$, the compatible integer current retail counts lie between

$$L(r)=\max\left(0,\left\lceil(1+g-0.005)r\right\rceil\right),\qquad
U(r)=\min\left(T_1,\left\lfloor(1+g+0.005)r\right\rfloor\right).$$

Retain only $r$ for which $L(r)\le U(r)$. For that $r$, the smallest and largest retail changes occur at the endpoints $L(r)-r$ and $U(r)-r$. Minimizing and maximizing those expressions over feasible prior retail counts gives $d_{\min}$ and $d_{\max}$. Thus,

$$\Delta T-d_{\max}\le\Delta N\le\Delta T-d_{\min}.$$

These are sharp extrema under the assumed inclusive rounding and channel definitions. The integer calculation uses rational arithmetic to preserve ties. A reported growth rate requires positive prior retail volume. A bound strictly above or below zero identifies an increase or decrease. An interval with opposite-signed endpoints admits both directions. An endpoint equal to zero leaves strictly directional movement unresolved at that endpoint. These are identification bounds. They carry no confidence level and need no probability distribution over feasible counts.

| Quarter | Prior total | Current total | Reported retail growth | Feasible change in non-retail units |
| --- | ---: | ---: | ---: | ---: |
| Q1 2025 | 53,031 | 47,067 | +14% | −11,924 to −5,965 |
| Q2 2025 | 44,405 | 51,848 | +68% | −13,634 to +7,430 |
| Q2 2026 | 51,848 | 65,669 | +9% | +8,896 to +13,820 |
| Q3 2026 | 44,349 | 76,650 | +42% | +13,453 to +32,296 |

In Q3 2026, total sales increased by 32,301 vehicles and the largest feasible retail increase was 18,848. At least 13,453 vehicles, or approximately 41.65% of the net total-sales increase, therefore came from non-retail sales under the rounding rule. In Q2 2025, both positive and negative non-retail changes are consistent with the disclosed +68% retail growth. The two quarters illustrate why the retail percentage alone cannot settle the channel bridge. [Q3 2026](https://www.prnewswire.com/news-releases/stellantis-reports-q3-sales-302896446.html) · [Q2 2025](https://www.prnewswire.com/news-releases/fca-us-reports-second-quarter-2025-us-sales-results-302496258.html)

![Feasible change in non-retail Ram 1500 sales](../figures/issuer_research/ram1500_nonretail_bounds.png)

![Reported retail and calculated total growth](../figures/issuer_research/ram1500_retail_total.png)

## Interpretation

Non-retail is the residual within reported U.S. sales. Its fleet composition, incentives, profitability and timing are unobserved in this dataset. The bounds also leave dealer sell-through timing, manufacturer invoicing, inventory changes and sustainable wholesale volumes unidentified. Selective retail disclosures can favor stronger nameplates or periods, and overlapping year-over-year comparisons share source observations. Adding more selected rows does not remove that selection risk. The public release applies no inferred shipment uplift or pricing adjustment. [Financial analysis](FINANCIAL_ANALYSIS.md) · [Reproduction](../README.md#reproduce-the-research)
