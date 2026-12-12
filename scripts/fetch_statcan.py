"""Download the Statistics Canada tables this project uses and keep only the rows it needs.

- 11-10-0239-01  Income of individuals by age group, gender and income source (2024 constant dollars)
- 18-10-0005-01  Consumer Price Index, annual average (used to convert 11-10-0239 back to nominal dollars)
- 11-10-0159-01  (archived) the same income series in 2011 constant dollars, for the accuracy check
- 11-10-0031-01  Tax filers' median employment income in current dollars, for the accuracy check

Outputs (small, committed):
  data/raw/statcan/income_11100239.csv
  data/raw/statcan/cpi_18100005.csv
"""
from __future__ import annotations

import csv
import io
import json
import zipfile

from common import CACHE, CITIES, RAW, http_get, http_post_json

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


if __name__ == "__main__":
    fetch_cpi()
    fetch_income()
    fetch_income_2011_vintage()
    fetch_t1ff()
