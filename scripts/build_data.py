"""Turn the raw StatCan and CMHC downloads into tidy CSVs and the JSON file the website reads.

Outputs
  data/processed/income.csv    one row per city x income source x age x gender x year (nominal dollars)
  data/processed/housing.csv   one row per city x housing series x year (nominal dollars)
  site/data/data.json          the same data, compacted for the website

Median employment income is also given after income tax, where data/tax/ covers the province and year: the tax a
single filer with only that employment income would owe (see tax_model.py and data/tax/README.md).

All dollar values are NOMINAL (current dollars). Table 11-10-0239 is published in 2024 constant dollars; it is
converted back with nominal_t = constant_t x CPI_t / CPI_2024, using the annual all-items CPI for Canada
(18-10-0005-01), which is the index Statistics Canada uses for its constant-dollar income series.
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import date

from common import CITIES, PROCESSED, RAW, ROOT, SITE
from fetch_cmhc import ABSORBED_YEARS, slug
from tax_model import TaxModel

CPI_BASE_YEAR = 2024

AGE_GROUPS = [
    ("15 years and over", "All ages (15+)"),
    ("15 to 24 years", "15 to 24"),
    ("25 to 34 years", "25 to 34"),
    ("35 to 44 years", "35 to 44"),
    ("45 to 54 years", "45 to 54"),
    ("25 to 54 years", "25 to 54"),
    ("55 to 64 years", "55 to 64"),
    ("65 years and over", "65+"),
]
GENDERS = [("Total - Gender", "Everyone"), ("Men+", "Men"), ("Women+", "Women")]
# The website shows employment income only; income.csv keeps total income as well.
INCOME_SOURCES = [("Employment income", "Employment income")]

RENT_COLUMNS = {"Studio": "studio", "1 Bedroom": "1br", "2 Bedroom": "2br", "3 Bedroom +": "3br", "Total": "total"}
RENT_LABELS = {"studio": "Studio", "1br": "1 bedroom", "2br": "2 bedrooms", "3br": "3+ bedrooms", "total": "All unit sizes"}
VALUE_COLUMNS = {
    "Single-Detached": ("single_detached", "Single-detached house"),
    "Semi-Detached": ("semi_detached", "Semi-detached house"),
    "Row": ("row", "Row house / townhouse"),
    "Duplex": ("duplex", "Duplex apartment"),
    "Low-Rise Apt.": ("low_rise", "Apartment, under 5 storeys"),
    "High-Rise Apt.": ("high_rise", "Apartment, 5+ storeys"),
    "Total": ("total", "All dwelling types"),
}
ABSORBED_TYPES = {
    "single_semi": ("Single / Semi-detached", "Single or semi-detached house"),
    "single": ("Single", "Single-detached house"),
    "semi": ("Semi-detached", "Semi-detached house"),
}

# Housing measures shown in the site's "Housing" menu. Each has sub-types (bedrooms or dwelling type).
MEASURES = [
    {
        "id": "rent_median", "label": "Median rent", "kind": "rent", "stat": "median", "freq": "annual",
        "source": "CMHC Rental Market Survey, October (HMIP table 2.2.21)",
        "note": "Purpose-built rental row and apartment buildings with 3+ units. Rents include sitting tenants, "
                "so where rent control applies they rise more slowly than asking rents for vacant units.",
        "default_sub": "2br",
    },
    {
        "id": "rent_avg", "label": "Average rent", "kind": "rent", "stat": "average", "freq": "annual",
        "source": "CMHC Rental Market Survey, October (HMIP table 2.2.11)",
        "note": "Same survey as the median rent, but the mean. Sensitive to new, expensive buildings entering the survey.",
        "default_sub": "2br",
    },
    {
        "id": "rent_condo_avg", "label": "Average condo rent", "kind": "rent", "stat": "average", "freq": "annual",
        "source": "CMHC Secondary Rental Market Survey: condominium apartments (HMIP table 4.4.2)",
        "note": "Condominium apartments rented out by their owners. CMHC publishes only the average for this survey.",
        "default_sub": "2br",
    },
    {
        "id": "price_new_median", "label": "Median price of new homes", "kind": "price", "stat": "median", "freq": "annual",
        "source": "CMHC Market Absorption Survey (HMIP table 1.9.1)",
        "note": "Newly completed homes sold (absorbed) in the year. New construction only, not resales. "
                "CMHC archived this series after 2022.",
        "default_sub": "single_semi",
    },
    {
        "id": "price_census_median", "label": "Median home value (Census)", "kind": "price", "stat": "median",
        "freq": "census",
        "source": "Census of Population / 2011 National Household Survey, via CMHC (HMIP table 6.6)",
        "note": "The owner's own estimate of what their home would sell for, every five years. "
                "Only years with a census can be chosen as the base year.",
        "default_sub": "total",
    },
]


def num(s: str):
    s = (s or "").strip().replace(",", "").replace("$", "")
    if not s or s.startswith("*") or s == "-":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_cmhc(path) -> list[list[str]]:
    text = path.read_bytes().decode("latin-1")
    return list(csv.reader(io.StringIO(text)))


def parse_historical(path):
    """Parse an HMIP 'Historical ...' export. Returns {column_name: {year: (value, quality)}}."""
    rows = read_cmhc(path)
    hi = next((i for i, r in enumerate(rows) if len(r) > 2 and r[0] == "" and any(r[1:])), None)
    if hi is None:
        return {}
    header = rows[hi]
    out: dict[str, dict[int, tuple]] = {}
    for r in rows[hi + 1:]:
        if not r or not r[0].strip():
            break
        m = re.match(r"(\d{4})", r[0].strip())
        if not m:
            break
        year = int(m.group(1))
        for j, name in enumerate(header):
            if not name or j >= len(r):
                continue
            has_quality = j + 1 < len(header) and header[j + 1] == ""
            quality = r[j + 1].strip() if has_quality and j + 1 < len(r) else ""
            v = num(r[j])
            if v is not None:
                out.setdefault(name.strip(), {})[year] = (v, quality)
    return out


def parse_absorbed(path, year: int, cmhc_type: str):
    rows = read_cmhc(path)
    subtitle = " ".join(rows[1]) if len(rows) > 1 else ""
    if "Median" in "".join(",".join(r) for r in rows) and not subtitle.startswith(f"{year} {cmhc_type}"):
        raise SystemExit(f"{path}: expected '{year} {cmhc_type}', file says {subtitle!r}")
    for i, r in enumerate(rows):
        if "Median" in r and i + 1 < len(rows):
            vals = dict(zip(rows[i], rows[i + 1]))
            return num(vals.get("Median")), num(vals.get("Units"))
    return None, None


def build_income():
    cpi = {int(r["year"]): float(r["cpi_all_items_canada"])
           for r in csv.DictReader((RAW / "statcan" / "cpi_18100005.csv").open(encoding="utf-8"))}
    geo_to_city = {c["geo"]: c["id"] for c in CITIES}
    province = {c["id"]: c["province"] for c in CITIES}
    tax = TaxModel()
    rows = []
    for r in csv.DictReader((RAW / "statcan" / "income_11100239.csv").open(encoding="utf-8")):
        city = geo_to_city.get(r["geo"])
        if not city:
            continue
        if r["uom"] != f"{CPI_BASE_YEAR} constant dollars":
            raise SystemExit(f"unexpected unit {r['uom']!r}: update CPI_BASE_YEAR")
        real = num(r["median_constant_2024"])
        if real is None:
            continue
        y = int(r["year"])
        nominal = real * cpi[y] / cpi[CPI_BASE_YEAR]
        after_tax = income_tax = cpp = ei = ""
        # The tax model's filer is under 65, so the 65+ group gets no after-tax figure.
        if (r["income_source"] == "Employment income" and r["age_group"] != "65 years and over"
                and tax.covers(y, province[city])):
            t = tax.tax(y, province[city], nominal)
            income_tax, cpp, ei = round(t["income_tax"]), round(t["cpp"]), round(t["ei"] + t["qpip"])
            after_tax = round(nominal) - income_tax
        rows.append({
            "city": city, "income_source": r["income_source"], "age_group": r["age_group"], "gender": r["gender"],
            "year": y, "median_nominal": round(nominal), "median_after_income_tax": after_tax,
            "income_tax": income_tax, "cpp_qpp_contribution": cpp, "ei_qpip_premium": ei,
            "median_constant_2024": round(real),
            "cpi": cpi[y], "quality": r["quality"],
        })
    return rows


def build_housing():
    rows = []
    for c in CITIES:
        for measure, table in (("rent_median", "2.2.21"), ("rent_avg", "2.2.11"), ("rent_condo_avg", "4.4.2")):
            for col, series in parse_historical(RAW / "cmhc" / table / f"{c['id']}.csv").items():
                sub = RENT_COLUMNS.get(col)
                if sub is None:
                    continue
                for y, (v, q) in series.items():
                    rows.append({"city": c["id"], "measure": measure, "sub": sub, "year": y, "value": v, "quality": q, "units": ""})
        for col, series in parse_historical(RAW / "cmhc" / "6.6" / f"{c['id']}.csv").items():
            if col not in VALUE_COLUMNS:
                continue
            for y, (v, q) in series.items():
                rows.append({"city": c["id"], "measure": "price_census_median", "sub": VALUE_COLUMNS[col][0], "year": y, "value": v, "quality": q, "units": ""})
        for sub, (cmhc_type, _) in ABSORBED_TYPES.items():
            for y in ABSORBED_YEARS:
                path = RAW / "cmhc" / "1.9.1" / c["id"] / f"{slug(cmhc_type)}_{y}.csv"
                if not path.exists():
                    continue
                median, units = parse_absorbed(path, y, cmhc_type)
                if median is not None:
                    rows.append({"city": c["id"], "measure": "price_new_median", "sub": sub, "year": y, "value": median, "quality": "", "units": units})
    return rows


# Off for now: tested on later years, the price estimates ran 15% to 50% too high (see backcast below).
ESTIMATES_BEFORE_1990 = False


def backcast(rows):
    """Estimates of rents and new-home prices for the years before CMHC's portal figures start.

    Each series is carried back from its first actual year at the growth rate of a related published series:
      new-home prices: the New Housing Price Index for the city (from 1981);
      rents: CMHC's average rent for apartment buildings of six units and over, same unit size (from 1987),
             and before that the rent component of the Consumer Price Index for the city (from 1971).
    Estimated rows are marked in the `estimate` column.
    """
    def table(name):
        out = {}
        for r in csv.DictReader((RAW / "statcan" / name).open(encoding="utf-8")):
            out[(r["city"], int(r["year"]))] = {k: float(v) for k, v in r.items() if k not in ("city", "year") and v}
        return out

    index, early = table("housing_indexes.csv"), table("cmhc_average_rent_six_units_34100133.csv")

    def rent_path(city, sub):
        """Year -> level of a series whose growth stands in for this rent, back to 1971."""
        col = sub if any(sub in v for (c, _), v in early.items() if c == city) else "2br"
        path = {y: v[col] for (c, y), v in early.items() if c == city and col in v}
        join = min(path)
        base = index.get((city, join), {}).get("rent_index")
        for (c, y), v in index.items():
            if c == city and y < join and base and "rent_index" in v:
                path[y] = path[join] * v["rent_index"] / base
        return path

    series = {}
    for r in rows:
        r["estimate"] = ""
        series.setdefault((r["city"], r["measure"], r["sub"]), {})[r["year"]] = r["value"]
    added = []
    for (city, measure, sub), values in series.items():
        if measure == "price_new_median":
            path = {y: v["new_housing_price_index"] for (c, y), v in index.items() if c == city and "new_housing_price_index" in v}
        elif measure in ("rent_median", "rent_avg"):
            path = rent_path(city, sub)
        else:
            continue
        first = min(values)
        if first not in path:
            continue
        for y in sorted(path):
            if y < first:
                added.append({"city": city, "measure": measure, "sub": sub, "year": y, "value": round(values[first] * path[y] / path[first]),
                              "quality": "", "units": "", "estimate": "yes"})
    return rows + added


def build_mortgage():
    """Mortgage rates, insurance premiums and down-payment rules by year, from data/mortgage/ (see its README)."""
    folder = ROOT / "data" / "mortgage"

    def table(name):
        return list(csv.DictReader((folder / name).open(encoding="utf-8")))

    # Rate used for each term: the average rate on new lending where it is published (2013 on, by insured or not),
    # and lenders' published rates before that.
    before = {"f5": "cmhc_5y", "f3": "posted_3y", "f1": "posted_1y", "var": "prime"}
    new = {"f5": "fixed_5y_plus", "f3": "fixed_3_to_5y", "f1": "fixed_1_to_3y", "var": "variable"}
    rates = {kind: {term: {} for term in before} for kind in ("insured", "uninsured")}
    last_year = None
    for r in table("rates.csv"):
        year = int(r["year"])
        for kind in rates:
            for term in before:
                value = r[f"new_{kind}_{new[term]}"] or (r[before[term]] if year < 2013 else "")
                if value:
                    rates[kind][term][year] = round(float(value), 3)
        if all(year in rates[k][t] for k in rates for t in before):
            last_year = year

    def in_force(rows, year):
        """Rows of the latest schedule that took effect on or before 1 July of that year."""
        dates = sorted({r["effective_date"] for r in rows if r["effective_date"] <= f"{year}-07-01"})
        return [r for r in rows if dates and r["effective_date"] == dates[-1]]

    def opt(text):
        return float(text) if text else None

    premiums, rules = {}, {}
    for year in range(1980, last_year + 1):
        bands = in_force(table("insurance_premiums.csv"), year)
        rule = in_force(table("down_payment_rules.csv"), year)
        if not bands or not rule:
            continue
        premiums[year] = sorted([float(r["ltv_up_to"]), float(r["premium_pct"])] for r in bands)
        r = rule[0]
        rules[year] = {k: opt(r[k]) for k in ("min_down_pct", "second_tier_price", "second_tier_pct",
                                             "max_insurable_price", "uninsured_min_down_pct")}
    return {"last_year": last_year, "rates": rates, "premiums": premiums, "rules": rules}


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {path}")


def main():
    income = build_income()
    housing = backcast(build_housing()) if ESTIMATES_BEFORE_1990 else build_housing()
    write_csv(PROCESSED / "income.csv", income)
    write_csv(PROCESSED / "housing.csv", housing)

    inc_series: dict = {}
    for r in income:
        if r["income_source"] not in dict(INCOME_SOURCES):
            continue
        key = f"{r['income_source']}|{r['age_group']}|{r['gender']}"
        inc_series.setdefault(r["city"], {}).setdefault(key, []).append([r["year"], r["median_nominal"], r["quality"]])
    deductions: dict = {}   # [year, income tax, CPP/QPP, EI (+QPIP)] on the median
    for r in income:
        if r["median_after_income_tax"] != "":
            key = f"{r['income_source']}|{r['age_group']}|{r['gender']}"
            deductions.setdefault(r["city"], {}).setdefault(key, []).append(
                [r["year"], r["income_tax"], r["cpp_qpp_contribution"], r["ei_qpip_premium"]])
    hou_series: dict = {}
    for r in housing:
        key = f"{r['measure']}|{r['sub']}"
        # Third item: CMHC's reliability grade, or "est" for an estimate from before the figures start.
        hou_series.setdefault(r["city"], {}).setdefault(key, []).append([r["year"], round(r["value"]), "est" if r.get("estimate") else r["quality"]])
    for d in (inc_series, deductions, hou_series):
        for city in d.values():
            for s in city.values():
                s.sort()

    subs = {
        "rent_median": RENT_LABELS, "rent_avg": RENT_LABELS, "rent_condo_avg": RENT_LABELS,
        "price_new_median": {k: v[1] for k, v in ABSORBED_TYPES.items()},
        "price_census_median": {v[0]: v[1] for v in VALUE_COLUMNS.values()},
    }
    site = {
        "generated": date.today().isoformat(),
        "cities": [{k: c[k] for k in ("id", "name", "province", "lat", "lon")} | {"income_geo": c["geo"]} for c in CITIES],
        "income": {
            "source": "Statistics Canada, Table 11-10-0239-01 (Survey of Consumer Finances 1976–1992, SLID 1993–2011, "
                      "Canadian Income Survey 2012+), converted from 2024 constant dollars to current dollars "
                      "with the Consumer Price Index (Table 18-10-0005-01).",
            "income_sources": [{"id": a, "label": b} for a, b in INCOME_SOURCES],
            "ages": [{"id": a, "label": b} for a, b in AGE_GROUPS],
            "genders": [{"id": a, "label": b} for a, b in GENDERS],
            "series": inc_series,
            "deductions": deductions,
            "deductions_source": "Income tax, CPP/QPP contributions and EI (plus QPIP) premiums a single filer with "
                                 "only this employment income would pay, from the federal and provincial tax forms "
                                 "for each year (data/tax/ in the repository).",
        },
        "mortgage": build_mortgage(),
        "housing": {
            "measures": [m | {"subs": [{"id": k, "label": v} for k, v in subs[m["id"]].items()]} for m in MEASURES],
            "series": hou_series,
        },
    }
    out = SITE / "data" / "data.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(site, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
