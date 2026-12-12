# Mortgage data

Mortgage rates, mortgage insurance premiums and down-payment rules. The site uses them to show the total cost of
buying a home: the down payment plus every mortgage payment.

Everything is in the dollars of the year it was paid. Nothing is adjusted for inflation.

## Files

| File | One row per | Contents |
|---|---|---|
| `rates.csv` | year | Annual averages of published mortgage rates, in percent. Written by `scripts/fetch_statcan.py`. |
| `insurance_premiums.csv` | schedule date, loan-to-value band | CMHC mortgage loan insurance premium, as a percent of the loan. |
| `down_payment_rules.csv` | rule change | Minimum down payment and when insurance is required. |

### `rates.csv`

| Column | Source | Years |
|---|---|---|
| `posted_1y`, `posted_3y`, `posted_5y` | Chartered banks' posted rates for 1-, 3- and 5-year mortgages. Statistics Canada Table 10-10-0145-01 (Bank of Canada), weekly. | 1980 or 1975 on |
| `prime` | Chartered banks' prime rate. Same table. | 1975 on |
| `cmhc_5y` | Conventional 5-year mortgage lending rate. Statistics Canada Table 34-10-0145-01 (CMHC), monthly. | 1975 on |
| `new_insured_*`, `new_uninsured_*` | Average rate on new mortgage lending, by insured or not and by variable or fixed term. Statistics Canada Table 10-10-0006-01 (Bank of Canada), monthly. | 2013 on |

A year is kept only if nearly all its weeks or months are published.

### Which rate the site uses

| Mortgage | To 2012 | 2013 on |
|---|---|---|
| 5-year fixed | `cmhc_5y` | `new_*_fixed_5y_plus` |
| 3-year fixed | `posted_3y` | `new_*_fixed_3_to_5y` |
| 1-year fixed | `posted_1y` | `new_*_fixed_1_to_3y` |
| Variable | `prime` | `new_*_variable` |

From 2013 the rates are what borrowers actually got. Before 2013 only lenders' published rates exist, and borrowers
often negotiated less. In 2013, the first year with both, the 5-year published rate was 4.17% and the average actual
rate 3.23%; the gap was smaller for the other types (under 0.7 points). So costs for purchases before 2013 are
somewhat overstated, more so after about 2000 when discounting became common.

### `insurance_premiums.csv` and `down_payment_rules.csv`

Each row names its source. The `status` column says whether a premium was read from an official source
(`confirmed`), from a newspaper or similar (`secondary source`), or carried over from a neighbouring schedule
because no source was found (`not confirmed`). The unconfirmed figures are the 85% band before June 1999 and the
bands below 95% between July 2003 and April 2005.

A rule or schedule applies to a purchase year if it was in force on 1 July of that year.

## How the total cost is calculated

For a home bought in a given year at that year's price:

1. Down payment: the chosen percent, or the legal minimum that year if higher.
2. If the down payment is below the insurance threshold (25% to 2006, 20% from 2007), the insurance premium for
   that loan-to-value band is added to the loan.
3. The loan is repaid monthly over 25 years. Fixed rates compound twice a year, variable rates monthly.
4. At the end of each term the remaining balance renews at that year's rate for the same type of mortgage, and the
   payment is recalculated. A variable rate is reset once a year.
5. Renewals after the last year in `rates.csv` use that last year's rate. The site draws those purchase years with
   a dashed line.

Total cost = down payment + all payments.

The site's "Monthly payment" option uses steps 1 to 3 only: the monthly payment in the year of purchase, at that
year's rate. It needs no assumption about later rates.

## Not modelled

- The price ceilings (1992 to September 2003) and first-time-buyer condition (1992 to 1998) on 5% down payments.
- Zero-down insured loans (late 2006 to October 2008) and amortizations longer than 25 years.
- Provincial sales tax on the insurance premium, land transfer tax, legal fees and other closing costs.
- Prepayments, refinancing, and selling before the mortgage is paid off.
