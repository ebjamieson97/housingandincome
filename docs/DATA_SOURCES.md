# Data sources

This project compares income with housing costs in Canadian cities. Both sides use **nominal (current) dollars**. No
series is deflated by the CPI. Each line on a chart is indexed to 100 in a base year the reader chooses, so the chart
shows whether housing costs grew faster or slower than income. Inflation affects both sides equally, so the
comparison needs no adjustment for it.

These sources were checked on 2026-12-11 against Statistics Canada's Web Data Service (WDS), CMHC's Housing Market
Information Portal (HMIP) and the publishers' own terms of use.

## Summary

| Need | Best open source | Years | Cities | Breakdowns |
|---|---|---|---|---|
| Median income, long run, by age and sex | StatCan 11-10-0239 (SCF, then SLID, then CIS surveys) | 1976–2024 | 8 CMAs | 7 age groups × gender |
| Median income, many cities | StatCan 11-10-0008 (T1 Family File, tax data) | 2000–2023 | about 150 CMAs and CAs | sex; age groups estimated (see below) |
| Median family income | StatCan 11-10-0017 (T1 Family File) | 2000–2023 | about 150 CMAs and CAs | family type, number of children |
| Median rent | CMHC Rental Market Survey (HMIP table 2.2.21) | 1990–2026 (Montréal from 1998) | all CMAs | studio, 1, 2 and 3+ bedrooms |
| Average rent | StatCan 34-10-0133 (CMHC data) | 1987/1992–2025 | areas with 10,000+ people | bachelor, 1, 2 and 3 bedrooms; structure type |
| Asking rent | StatCan 46-10-0092 (experimental) | 2019–2026, quarterly | 42 CMAs | house or apartment × bedrooms |
| Median price of new homes | CMHC Market Absorption Survey (HMIP table 1.9.1) | 1990–2022 (Montréal from 1998); series now archived | CMAs | single and semi-detached only |
| Median dwelling value | Census of Population | 2011, 2016, 2021 (medians); 1986–2006 (averages only) | all CMAs | structural type, **bedrooms** |
| Median assessed value | StatCan CHSP 46-10-0093 (with the older 46-10-0053) | 2018–2024 | 35 CMAs, none in Quebec | property type |
| Resale benchmark price | CREA MLS® Home Price Index | 2005–2026, monthly | about 60 boards and regions | property type |

**The main gap is resale house prices.** No open source gives annual median resale prices in dollars over a long
period for all major cities. The CREA MLS® Home Price Index fits best, but CREA's terms forbid publishing it without
written permission (see [House prices](#house-prices)).

## Income

### 11-10-0239: Income of individuals by age group, gender and income source

- **Cities:** Québec, Montréal, Ottawa-Gatineau, Toronto, Winnipeg, Calgary, Edmonton and Vancouver, plus Canada and
  the provinces.
- **Years:** 1976–2024, with no gaps in any age × gender cell for these CMAs.
- **Age groups:** 15+, 15–24, 25–54, 25–34, 35–44, 45–54, 55–64 and 65+. Gender: total, men+ and women+.
- **Units: 2024 constant dollars.** The table is CPI-adjusted. We convert it back to nominal dollars:
  `nominal_t = constant_t × CPI_t / CPI_2024`. This undoes the adjustment exactly, apart from rounding, because
  deflating scales every person's income in a year by the same factor, so the median scales by that factor too.
  - **To check:** confirm that StatCan deflates with the annual all-items CPI for Canada (table 18-10-0005-01), not a
    provincial CPI. Then test the conversion against a nominal median published elsewhere.
- **Quality:** each value has a grade from A (excellent) to E (use with caution), based on the coefficient of
  variation. Small cells such as "men 15–24 in Winnipeg" are often graded C or D. The site should show the grade.
- **Survey changes:** SCF ran 1976–1992, SCF and SLID were combined for 1993–1997, SLID ran 1998–2011 and CIS began in
  2012. CIS methods changed again for 2021 and 2022. The youngest group was 16–24 before 2022.

### 11-10-0008: Tax filers and dependants with income by total income, sex and age

- **Cities:** 195 geographies, covering every CMA and CA.
- **Years:** 2000–2023. Units: **current dollars**.
- **Median total income** is published by sex, for all ages only. For Toronto it rose from $24,100 in 2000 to
  $41,900 in 2023.
- **Age groups** (0–24, 25–34, 35–44, 45–54, 55–64, 65+, 65–74 and 75+) come only as counts in income brackets
  (≥$5k, $10k, $15k, $20k, $25k, $35k, $50k, $75k, $100k and up). We estimate their medians by linear interpolation
  within the bracket that holds the median.
  - **Test:** we estimated Toronto's medians for both sexes, men and women in 2000–2023 and compared them with the
    published values. Linear interpolation was 0.1–1.3% too high. Pareto interpolation was worse, 0–2.4% too low. The
    error grows slightly over time, so it adds at most about 1 point of drift to an index. The site must label these
    medians as estimates.
  - The youngest group is 0–24, which includes teenagers with small incomes. It is not comparable to 15–24 in
    11-10-0239.

### 11-10-0017: Census families, including median family income

- **Years:** 2000–2023, current dollars, for the same 195 geographies as 11-10-0008.
- **Measures:** median before-tax and after-tax family income, by family type (couple, one-parent, persons not in a
  census family) and number of children.
- This is the closest annual measure to the household income usually used in affordability ratios.

### Census

- **Years:** 1981–2021, every five years, in **nominal** dollars. Each census reports income for the previous calendar
  year, so the 2021 Census reports 2020 income, including CERB and other COVID benefits.
- **Measures:** median household and individual income by CMA. Tables 98-10-0064 and 98-10-0068 (2021) give medians
  by 11 age groups × gender.
- **Do not use the cross-census comparison columns.** For example, the 2015 values in 98-10-0064 are in 2020 dollars.
  Take each year's figures from that census's own release instead.

## Rent

### CMHC Rental Market Survey: median rent (HMIP table 2.2.21)

- **Years:** 1990–2026 for Toronto, Vancouver and Calgary; 1998–2026 for Montréal. Measured each October.
- **Bedrooms:** studio, 1, 2 and 3+. It can also be filtered to row or apartment buildings. Each value has a
  reliability code from a to d.
- **Download:** POST a form to `https://www03.cmhc-schl.gc.ca/hmip-pimh/en/TableMapChart/ExportTable` with
  `TableId=2.2.21&GeographyId=<CMA id>&GeographyTypeId=3&exportType=csv`. The CSV is latin-1 encoded, with title lines
  above the data and notes below it. CMA ids include Toronto 2270, Vancouver 2410, Montréal 1060 and Calgary 0140.
  The [`cmhc` R package](https://github.com/mountainMath/cmhc) lists the other tables.
- **Coverage:** privately initiated row and apartment buildings with 3 or more units, in centres of 10,000+ people.
  Condo rentals, secondary suites and social housing are excluded.
- **Caveat: the rent covers sitting tenants as well as new leases.** The figure combines rents paid by current
  tenants with asking rents for vacant units. Where rent control applies (Ontario, Quebec, BC, and others), it lags
  asking rents well behind. CMHC reported in 2024–25 that rents on turnover units can be about 30% above those for
  continuing tenants. Show asking rents (46-10-0092, 2019+) alongside it where possible.
- **Caveat: the CMA boundaries change.** HMIP uses a different census definition of each CMA in different periods.

### 34-10-0133: CMHC average rents

- **Years:** 1987–2025 for apartments in buildings of 6+ units; 1992–2025 for row and apartment buildings of 3+ units,
  with no gaps for the major CMAs.
- Use this as a fallback or a check on the CMHC medians.

## House prices

| Option | Measures | Open? | Problem |
|---|---|---|---|
| Census median dwelling value | The owner's estimate of what the home would sell for | Yes | Every 5 years; medians only from 2011, averages for 1986–2006 |
| CMHC median price of absorbed homes | Price of **newly built** single and semi-detached homes | Yes (CMHC licence) | New homes only; ends in 2022 |
| CHSP assessment value | Assessed value set by property assessment authorities | Yes | 2018 onward only; no Quebec |
| CHSP sale price (46-10-0057, 46-10-0099) | Median sale price | Yes | Only NS, NB, BC, NL, MB and YT, from 2018 |
| **CREA MLS® HPI** | Benchmark resale price by property type | **No.** It may not be "published or displayed in whole or in part" without CREA's written consent. | Needs permission (support@crea.ca) |
| CREA average MLS® price, by board | Average resale price | No; sold through CREA's Stats Centre | Paid and restricted |
| Teranet–National Bank HPI | Repeat-sales index only, no dollar amounts | Personal, non-commercial use only; deriving "other data" from it is prohibited | Cannot be turned into dollar prices |
| Real estate boards (TRREB 1980+, GVR, CREB, Centris) | Mostly averages; CREB and Centris publish medians | No clear terms; assume all rights reserved | Each board differs; would need permission |

**Bedrooms for home prices** are only available from the census: 98-10-0256 (2021), 98-400-X2016232 (2016),
97-554-XCB2006042 (2006) and 97F0021XCB2001009 (2001). They give dwelling value by number of bedrooms (0, 1, 2, 3,
4+). No standard census table gives rent by bedrooms, but CMHC does.

## Licences

- **Statistics Canada:** [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence).
  Redistribution is allowed with attribution.
- **CMHC:** CMHC's data licence grants a royalty-free, revocable licence that allows redistribution. Products built on
  the data must say: "Adapted from Canada Mortgage and Housing Corporation (CMHC) … This does not constitute an
  endorsement…". open.canada.ca also lists HMIP under the Open Government Licence – Canada.
- **CREA and Teranet:** may not be redistributed. Do not commit their files to the repository.

## Decisions (2026-12-11)

1. **Income comes from 11-10-0239**, converted back to nominal dollars with the CPI. This covers the 8 CMAs in that
   table, with age, gender and income-source filters.
   - **Check:** the converted Canada-wide medians for 2000–2023 come within about 3% of the T1FF current-dollar
     medians (11-10-0008) every year, with no trend over time. Census median household income (via CMHC) is offered
     as a second income measure.
2. **All housing data comes from CMHC:**
   - median and average rent by bedroom count (RMS)
   - average condo rent (SRMS)
   - median price of newly built homes (Market Absorption Survey, 1990–2022)
   - census median dwelling value by structural type
3. **CREA and Teranet are not used.**
4. **Every chart shows** the data source, whether it is a median or an average, and quality grades. It never mixes
   concepts within one line.
5. **Possible extension:** add more cities from 2000 onward, using T1FF income (11-10-0008 or 11-10-0017) with the
   CMHC housing series.
