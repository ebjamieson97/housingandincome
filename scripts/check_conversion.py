"""Check how accurately the income series is converted from constant dollars back to current dollars.

Two checks, written to site/data/checks.json for the methodology page:

1. Two vintages. Statistics Canada published the same survey series in 2011 constant dollars (archived table
   11-10-0159) and in 2024 constant dollars (table 11-10-0239). Converting each back with the CPI should give the
   same current-dollar median. Only cells defined the same way in both tables are compared: age groups 25-34 to 65+,
   years 1976-2005 (Statistics Canada later revised 2006-2011).

2. Independent source. Table 11-10-0031 (tax filers) publishes median employment income directly in current dollars from
   2000. It counts a slightly different population, so it checks the level, not the last percent.
"""
from __future__ import annotations

import csv
import json
import statistics

from common import CITIES, RAW, SITE

AGES = ["25 to 34 years", "35 to 44 years", "45 to 54 years", "55 to 64 years", "65 years and over"]
SEX = {"Both sexes": "Total - Gender", "Males": "Men+", "Females": "Women+"}
EXAMPLE_YEARS = [1976, 1980, 1985, 1990, 1995, 2000, 2005]
T1FF_YEARS = [2000, 2005, 2010, 2015, 2020, 2023]


def load():
    sc = RAW / "statcan"
    cpi = {int(r["year"]): float(r["cpi_all_items_canada"]) for r in csv.DictReader((sc / "cpi_18100005.csv").open(encoding="utf-8"))}
    new = {}
    for r in csv.DictReader((sc / "income_11100239.csv").open(encoding="utf-8")):
        if r["income_source"] == "Employment income" and r["median_constant_2024"]:
            new[(r["geo"], r["age_group"], r["gender"], int(r["year"]))] = float(r["median_constant_2024"])
    old = {}
    for r in csv.DictReader((sc / "income_11100159_2011_dollars.csv").open(encoding="utf-8")):
        old[(r["geo"], r["age_group"], SEX[r["sex"]], int(r["year"]))] = float(r["median_constant_2011"])
    t1 = {}
    for r in csv.DictReader((sc / "t1ff_median_employment_11100031.csv").open(encoding="utf-8")):
        t1[(r["geo"], int(r["year"]))] = float(r["median_employment_income_current_dollars"])
    return cpi, new, old, t1


def main() -> None:
    cpi, new, old, t1 = load()
    geos = [c["geo"] for c in CITIES]
    name = {c["geo"]: c["name"] for c in CITIES} | {"Canada": "Canada"}

    # ---- Check 1: two vintages ----
    diffs = []
    for (geo, age, gender, year), v2011 in old.items():
        if geo not in geos or age not in AGES or not 1976 <= year <= 2005:
            continue
        v2024 = new.get((geo, age, gender, year))
        if v2024 is None:
            continue
        a = v2011 * cpi[year] / cpi[2011]
        b = v2024 * cpi[year] / cpi[2024]
        diffs.append(abs(b - a) / a * 100)
    diffs.sort()
    example_key = ("Toronto, Ontario", "25 to 34 years", "Men+")
    rows1 = []
    for y in EXAMPLE_YEARS:
        v2011, v2024 = old[example_key + (y,)], new[example_key + (y,)]
        a, b = v2011 * cpi[y] / cpi[2011], v2024 * cpi[y] / cpi[2024]
        rows1.append({"year": y, "cpi": cpi[y], "v2011": v2011, "raw_from_2011": round(a), "v2024": v2024,
                      "raw_from_2024": round(b), "diff": round(b - a), "diff_pct": round((b - a) / a * 100, 2)})
    check1 = {
        "example_label": "Toronto, men aged 25 to 34, median employment income",
        "cpi_2011": cpi[2011], "cpi_2024": cpi[2024],
        "rows": rows1,
        "summary": {
            "n": len(diffs),
            "median_abs_pct": round(statistics.median(diffs), 2),
            "p95_abs_pct": round(diffs[int(len(diffs) * 0.95)], 2),
            "max_abs_pct": round(diffs[-1], 2),
            "share_within_half_pct": round(sum(d <= 0.5 for d in diffs) / len(diffs) * 100, 1),
        },
    }

    # ---- Check 2: tax filers ----
    def converted(geo, y):
        return new[(geo, "15 years and over", "Total - Gender", y)] * cpi[y] / cpi[2024]

    rows2 = []
    for y in T1FF_YEARS:
        c, t = converted("Canada", y), t1[("Canada", y)]
        rows2.append({"year": y, "constant_2024": new[("Canada", "15 years and over", "Total - Gender", y)],
                      "converted": round(c), "tax_filers": round(t), "diff_pct": round((c - t) / t * 100, 1)})
    by_geo = []
    for geo in ["Canada"] + geos:
        r = [(converted(geo, y) - t1[(geo, y)]) / t1[(geo, y)] * 100 for y in range(2000, 2024) if (geo, y) in t1]
        by_geo.append({"geo": name[geo], "years": len(r), "mean_pct": round(statistics.mean(r), 1),
                       "min_pct": round(min(r), 1), "max_pct": round(max(r), 1)})
    check2 = {"rows": rows2, "by_geo": by_geo}

    out = SITE / "data" / "checks.json"
    out.write_text(json.dumps({"vintages": check1, "tax_filers": check2}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(check1["summary"]))
    for r in rows1:
        print(r)
    for r in rows2:
        print(r)
    for r in by_geo:
        print(r)


if __name__ == "__main__":
    main()
