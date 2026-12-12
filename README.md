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
| `site/` | The static website: the explorer (`index.html`, `app.js`), the methods page (`methodology.html`) and `data/` |
| `docs/` | [DATA_SOURCES.md](docs/DATA_SOURCES.md) explains which sources were considered and why these were chosen |

## Cities and coverage

The eight census metropolitan areas in Statistics Canada Table 11-10-0239: Québec, Montréal, Ottawa, Toronto,
Winnipeg, Calgary, Edmonton and Vancouver.

| Series | Source | Years |
|---|---|---|
| Median individual income by age group, gender and income source | Statistics Canada 11-10-0239-01, converted to current dollars | 1976–2024 |
| Median household income | Census of Population via CMHC | 2006, 2011, 2016, 2021 |
| Median and average rent by bedroom count (studio to 3+ bedrooms) | CMHC Rental Market Survey | 1990–2026 (Montréal from 1998) |
| Average condo rent by bedroom count | CMHC Secondary Rental Market Survey | 2007–2026 |
| Median price of newly built single and semi-detached homes | CMHC Market Absorption Survey | 1990–2022 |
| Median owner-estimated home value by dwelling type | Census of Population via CMHC | 2006, 2011, 2016, 2021 |

### Converting income to current dollars

Table 11-10-0239 is published in 2024 constant dollars. We convert it back with

```
nominal(year) = constant_2024(year) × CPI(year) / CPI(2024)
```

using the annual all-items CPI for Canada (Table 18-10-0005-01). That is the index Statistics Canada uses for the
forward conversion. The result is exact up to rounding: deflating multiplies every person's income in a year by the
same factor, so the median is multiplied by that factor too.

Two checks, run by `scripts/check_conversion.py` and shown on the site's methods page:

- **Two editions agree.** Archived Table 11-10-0159 published the same series in 2011 constant dollars. Converted
  back, the two editions differ by 0.08% at the median and 0.74% at most across 3,574 comparable figures
  (1976–2005).
- **It matches tax data.** For Canada, the converted medians stay within about 3% of the current-dollar medians in
  Table 11-10-0008 (tax filers) every year from 2000 to 2023.

## Running it

You need Python 3.12. The scripts use only the standard library.

```
python -X utf8 scripts/fetch_statcan.py      # Statistics Canada tables (about 25 MB download, cached in data/cache/)
python -X utf8 scripts/fetch_cmhc.py         # CMHC exports (about 1,000 small files; skips files already downloaded)
python -X utf8 scripts/build_data.py         # writes data/processed/*.csv and site/data/data.json
python -X utf8 scripts/build_map.py          # writes site/data/canada.json (province outlines, already projected)
python -X utf8 scripts/check_conversion.py   # writes site/data/checks.json (accuracy checks for the methods page)
python -m http.server 8000 --directory site  # open http://localhost:8000
```

Pushing changes under `site/` to `main` republishes the website through GitHub Actions
(`.github/workflows/pages.yml`).

## Data sources and terms of use

- **Statistics Canada** data is used under the
  [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence). Adapted from Statistics Canada,
  Tables 11-10-0239-01 and 18-10-0005-01. This does not constitute an endorsement by Statistics Canada of this product.
- **CMHC** data is used under CMHC's data licence. Adapted from Canada Mortgage and Housing Corporation (CMHC),
  Housing Market Information Portal. This does not constitute an endorsement by CMHC of this product.
- Map: province outlines from Natural Earth (public domain), drawn in a Lambert conformal conic projection.

## Licence

Code: MIT. Data: the terms of each source above.
