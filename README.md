# Income vs. Housing in Canadian Cities

An open map of Canadian cities that compares median income with median rent and home prices over time. Click a city
to see both series indexed to a base year you choose (base year = 100). Filter income by age group, gender and income
source, and housing by measure and unit size or dwelling type.

**All figures are in current (nominal) dollars.** No series is adjusted for inflation. Inflation affects income and
housing alike, so comparing the two raw series is a fair test.

**Website:** https://ebjamieson97.github.io/housingandincome/

## What is in this repository

| Folder | Contents |
|---|---|
| `scripts/` | Python scripts that download the data and build the website's data file (standard library only) |
| `data/raw/` | The downloaded source data, kept as published (Statistics Canada extracts and CMHC CSV exports) |
| `data/processed/` | Tidy CSVs: `income.csv` and `housing.csv`, one row per city, series and year |
| `data/tax/` | Federal and provincial income tax rates, brackets and credits by year, with sources (see its README) |
| `site/` | The static website: the explorer (`index.html`, `app.js`), the methods page (`methodology.html`) and `data/` |

## Cities and coverage

The eight census metropolitan areas in Statistics Canada Table 11-10-0239: Québec, Montréal, Ottawa, Toronto,
Winnipeg, Calgary, Edmonton and Vancouver.

| Series | Source | Years |
|---|---|---|
| Median individual income by age group, gender and income source | Statistics Canada 11-10-0239-01, converted to current dollars | 1976–2024 |
| Median and average rent by bedroom count (studio to 3+ bedrooms) | CMHC Rental Market Survey | 1990–2026 (Montréal from 1998) |
| Average condo rent by bedroom count | CMHC Secondary Rental Market Survey | 2007–2026 |
| Median price of newly built single and semi-detached homes | CMHC Market Absorption Survey | 1990–2022 |
| Median owner-estimated home value by dwelling type | Census of Population via CMHC | 2006, 2011, 2016, 2021 |
