"""Download the Statistics Canada tables this project uses and keep only the rows it needs.

- 11-10-0239-01  Income of individuals by age group, gender and income source (2024 constant dollars)
- 18-10-0005-01  Consumer Price Index, annual average (used to convert 11-10-0239 back to nominal dollars)
- 11-10-0159-01  (archived) the same income series in 2011 constant dollars, for the accuracy check
- 11-10-0031-01  Tax filers' median employment income in current dollars, for the accuracy check
- 10-10-0145-01  Bank of Canada: chartered banks' posted mortgage rates and prime rate (weekly)
- 34-10-0145-01  CMHC conventional 5-year mortgage lending rate (monthly)
- 10-10-0006-01  Bank of Canada: interest rates on new mortgage lending, by type (monthly, from 2013)

Outputs (small, committed):
  data/raw/statcan/income_11100239.csv
  data/raw/statcan/cpi_18100005.csv
  data/mortgage/rates.csv
"""
from __future__ import annotations

import csv
import io
import json
import zipfile

from common import CACHE, CITIES, RAW, ROOT, http_get, http_post_json

WDS = "https://www150.statcan.gc.ca/t1/wds/rest"


def download_table(pid: str) -> zipfile.ZipFile:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{pid}-eng.zip"
    if not path.exists():
        url = json.loads(http_get(f"{WDS}/getFullTableDownloadCSV/{pid}/en"))["object"]
        print(f"downloading {pid} from {url}")
        path.write_bytes(http_get(url, timeout=600))
    return zipfile.ZipFile(path)


def rows(zf: zipfile.ZipFile, pid: str):
    with zf.open(f"{pid}.csv") as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def fetch_income() -> None:
    pid = "11100239"
    geos = {c["geo"] for c in CITIES} | {"Canada"}
    keep_sources = {"Total income", "Employment income"}
    out = RAW / "statcan" / "income_11100239.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "geo", "age_group", "gender", "income_source", "median_constant_2024", "uom", "quality"])
        for r in rows(download_table(pid), pid):
            if r["Statistics"] != "Median income (excluding zeros)":
                continue
            if r["GEO"] not in geos or r["Income source"] not in keep_sources:
                continue
            w.writerow([r["REF_DATE"], r["GEO"], r["Age group"], r["Gender"], r["Income source"],
                        r["VALUE"], r["UOM"], r["STATUS"]])
            n += 1
    print(f"wrote {n} rows to {out}")
    missing = geos - {r[1] for r in csv.reader(out.open(encoding="utf-8"))}
    if missing:
        raise SystemExit(f"GEO labels not found in 11-10-0239: {missing}")


def fetch_cpi() -> None:
    pid = "18100005"
    out = RAW / "statcan" / "cpi_18100005.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "cpi_all_items_canada", "uom"])
        for r in rows(download_table(pid), pid):
            if r["GEO"] == "Canada" and r["Products and product groups"] == "All-items" and r["VALUE"]:
                w.writerow([r["REF_DATE"], r["VALUE"], r["UOM"]])
    print(f"wrote {out}")


def fetch_income_2011_vintage() -> None:
    """Archived table 11-10-0159: the same survey series published in 2011 constant dollars (1976-2011).

    Used only to check the conversion back to current dollars (see scripts/check_conversion.py).
    """
    pid = "11100159"
    geos = {c["geo"] for c in CITIES} | {"Canada"}
    out = RAW / "statcan" / "income_11100159_2011_dollars.csv"
    n = 0
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "geo", "age_group", "sex", "median_constant_2011", "uom"])
        for r in rows(download_table(pid), pid):
            if (r["Income recipient"] == "Median income of recipients" and r["Income source"] == "Earnings"  # the older name for employment income
                    and r["GEO"] in geos and r["VALUE"]):
                w.writerow([r["REF_DATE"], r["GEO"], r["Age group"], r["Sex"], r["VALUE"], r["UOM"]])
                n += 1
    print(f"wrote {n} rows to {out}")


def fetch_t1ff() -> None:
    """Table 11-10-0031 (tax filers, current dollars): median employment income, both sexes, all ages.

    Used only as an independent check on the converted income series.
    """
    pid = 11100031
    meta = http_post_json(f"{WDS}/getCubeMetadata", [{"productId": pid}])[0]["object"]
    member = {m["memberNameEn"]: m["memberId"] for m in meta["dimension"][0]["member"]}
    stat = next(m["memberId"] for m in meta["dimension"][2]["member"]
                if m["memberNameEn"] == "Median employment income of tax filers with employment income")
    names = {"Ottawa-Gatineau, Ontario/Quebec": "Ottawa - Gatineau, combined Ontario/Quebec"}
    geos = ["Canada"] + [c["geo"] for c in CITIES]
    payload = [{"productId": pid, "coordinate": f"{member[names.get(g, g)]}.1.{stat}.0.0.0.0.0.0.0", "latestN": 40}
               for g in geos]
    res = http_post_json(f"{WDS}/getDataFromCubePidCoordAndLatestNPeriods", payload)
    by_coord = {r["object"]["coordinate"]: r["object"]["vectorDataPoint"] for r in res if r["status"] == "SUCCESS"}
    out = RAW / "statcan" / "t1ff_median_employment_11100031.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "geo", "median_employment_income_current_dollars"])
        for geo, p in zip(geos, payload):
            for pt in by_coord[p["coordinate"]]:
                if pt["value"] is not None:
                    w.writerow([pt["refPer"][:4], geo, pt["value"]])
    print(f"wrote {out}")


# Mortgage rate series: column name -> (table, coordinate).
MORTGAGE_SERIES = {
    "posted_1y": (10100145, "1.33.0.0.0.0.0.0.0.0"),
    "posted_3y": (10100145, "1.34.0.0.0.0.0.0.0.0"),
    "posted_5y": (10100145, "1.35.0.0.0.0.0.0.0.0"),
    "prime": (10100145, "1.4.0.0.0.0.0.0.0.0"),
    "cmhc_5y": (34100145, "1.0.0.0.0.0.0.0.0.0"),
    "new_insured_variable": (10100006, "1.2.2.0.0.0.0.0.0.0"),
    "new_insured_fixed_1_to_3y": (10100006, "1.4.2.0.0.0.0.0.0.0"),
    "new_insured_fixed_3_to_5y": (10100006, "1.5.2.0.0.0.0.0.0.0"),
    "new_insured_fixed_5y_plus": (10100006, "1.6.2.0.0.0.0.0.0.0"),
    "new_uninsured_variable": (10100006, "1.8.2.0.0.0.0.0.0.0"),
    "new_uninsured_fixed_1_to_3y": (10100006, "1.10.2.0.0.0.0.0.0.0"),
    "new_uninsured_fixed_3_to_5y": (10100006, "1.11.2.0.0.0.0.0.0.0"),
    "new_uninsured_fixed_5y_plus": (10100006, "1.12.2.0.0.0.0.0.0.0"),
}


def fetch_mortgage_rates() -> None:
    """Annual averages of the published weekly or monthly mortgage rates, in percent.

    A year is kept for a series only if it has at least 11 monthly (or 48 weekly) observations.
    """
    payload = [{"productId": pid, "coordinate": coord, "latestN": 4000} for pid, coord in MORTGAGE_SERIES.values()]
    res = http_post_json(f"{WDS}/getDataFromCubePidCoordAndLatestNPeriods", payload)
    table: dict[int, dict[str, float]] = {}
    # The service does not return the series in the order asked for, so match them up by table and coordinate.
    answers = {(r["object"]["productId"], r["object"]["coordinate"]): r["object"]["vectorDataPoint"]
               for r in res if r["status"] == "SUCCESS"}
    for name, key in MORTGAGE_SERIES.items():
        if key not in answers:
            raise SystemExit(f"{name}: not returned")
        by_year: dict[int, list[float]] = {}
        for pt in answers[key]:
            if pt["value"] is not None:
                by_year.setdefault(int(pt["refPer"][:4]), []).append(float(pt["value"]))
        weekly = MORTGAGE_SERIES[name][0] == 10100145
        for year, values in by_year.items():
            if len(values) >= (48 if weekly else 11):
                table.setdefault(year, {})[name] = round(sum(values) / len(values), 3)
    out = ROOT / "data" / "mortgage" / "rates.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year"] + list(MORTGAGE_SERIES))
        for year in sorted(table):
            if year >= 1975:
                w.writerow([year] + [table[year].get(name, "") for name in MORTGAGE_SERIES])
    print(f"wrote {out}")


# Price indexes used to carry rents and new-home prices back before CMHC's dollar figures start.
# column -> (table, name of the series within the table, geography for Ottawa)
INDEX_SERIES = {
    "new_housing_price_index": (18100205, "Total (house and land)"),
    "rent_index": (18100004, "Rented accommodation"),
}
# CMHC average rents in dollars for apartment buildings of six units and over, which start in 1987,
# earlier than the portal's figures: column -> name of the unit type in table 34-10-0133.
EARLY_RENTS = {"studio": "Bachelor units", "1br": "One bedroom units", "2br": "Two bedroom units", "3br": "Three bedroom units"}


def _members(pid: int) -> list[dict[str, int]]:
    """Member name -> id for each dimension of a table."""
    meta = http_post_json(f"{WDS}/getCubeMetadata", [{"productId": pid}])[0]["object"]
    return [{m["memberNameEn"]: m["memberId"] for m in d["member"]} for d in meta["dimension"]]


def _annual(pid: int, coords: dict[str, str], need: int) -> dict[str, dict[int, float]]:
    """Annual means of the series at these coordinates, for years with at least `need` observations."""
    payload = [{"productId": pid, "coordinate": c, "latestN": 1000} for c in coords.values()]
    res = http_post_json(f"{WDS}/getDataFromCubePidCoordAndLatestNPeriods", payload)
    answers = {r["object"]["coordinate"]: r["object"]["vectorDataPoint"] for r in res if r["status"] == "SUCCESS"}
    out: dict[str, dict[int, float]] = {}
    for key, coord in coords.items():
        by_year: dict[int, list[float]] = {}
        for pt in answers.get(coord, []):
            if pt["value"] is not None:
                by_year.setdefault(int(pt["refPer"][:4]), []).append(float(pt["value"]))
        out[key] = {y: sum(v) / len(v) for y, v in by_year.items() if len(v) >= need}
    return out


def fetch_housing_indexes() -> None:
    """Series used to estimate rents and new-home prices before the portal's figures start.

    The new housing price index and the rent index by city, as annual means of the monthly figures, and
    CMHC's October average rents for apartment buildings of six units and over.
    Ottawa uses the Ontario part of Ottawa-Gatineau, the only part the indexes publish.
    """
    def geo(c):
        return "Ottawa-Gatineau, Ontario part, Ontario/Quebec" if c["id"] == "ottawa" else c["geo"]

    def coord(ids):
        return ".".join(str(i) for i in ids + [0] * (10 - len(ids)))

    table: dict[tuple[str, int], dict[str, float]] = {}
    for name, (pid, series) in INDEX_SERIES.items():
        dims = _members(pid)
        coords = {c["id"]: coord([dims[0][geo(c)], dims[1][series]]) for c in CITIES}
        for city, years in _annual(pid, coords, 12).items():
            for year, value in years.items():
                table.setdefault((city, year), {})[name] = round(value, 2)
    out = RAW / "statcan" / "housing_indexes.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["city", "year"] + list(INDEX_SERIES))
        for (city, year) in sorted(table):
            w.writerow([city, year] + [table[(city, year)].get(name, "") for name in INDEX_SERIES])
    print(f"wrote {out}")

    pid = 34100133
    dims = _members(pid)
    rents: dict[tuple[str, int], dict[str, float]] = {}
    for name, unit in EARLY_RENTS.items():
        coords = {c["id"]: coord([dims[0][geo(c)], dims[1]["Apartment structures of six units and over"], dims[2][unit]])
                  for c in CITIES}
        for city, years in _annual(pid, coords, 1).items():
            for year, value in years.items():
                rents.setdefault((city, year), {})[name] = round(value)
    out = RAW / "statcan" / "cmhc_average_rent_six_units_34100133.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["city", "year"] + list(EARLY_RENTS))
        for (city, year) in sorted(rents):
            w.writerow([city, year] + [rents[(city, year)].get(name, "") for name in EARLY_RENTS])
    print(f"wrote {out}")


if __name__ == "__main__":
    fetch_housing_indexes()
    fetch_cpi()
    fetch_income()
    fetch_income_2011_vintage()
    fetch_t1ff()
    fetch_mortgage_rates()
