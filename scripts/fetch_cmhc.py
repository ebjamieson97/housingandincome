"""Download CMHC Housing Market Information Portal (HMIP) tables for each city.

Each file is saved exactly as CMHC exports it (latin-1 CSV with title lines and notes), under
data/raw/cmhc/<table>/. Files that already exist are skipped, so the script can be re-run.

Tables
  2.2.21  Rental Market Survey: historical median rent by bedroom type (October)
  2.2.11  Rental Market Survey: historical average rent by bedroom type (October)
  4.4.2   Secondary Rental Market Survey: condominium apartment average rent by bedroom type
  1.9.1   Market Absorption Survey: price percentiles of newly completed (absorbed) homes, one file per year and type
  6.6     Census: historical median value of owner-occupied dwellings, by structural type
  7.63    Census: historical household income, average and median
"""
from __future__ import annotations

import argparse
import time

from common import CITIES, RAW, http_post_form

URL = "https://www03.cmhc-schl.gc.ca/hmip-pimh/en/TableMapChart/ExportTable"
OUT = RAW / "cmhc"

HISTORICAL_TABLES = ["2.2.21", "2.2.11", "4.4.2", "6.6", "7.63"]
ABSORBED_TYPES = ["Single / Semi-detached", "Single", "Semi-detached"]
ABSORBED_YEARS = range(1990, 2023)  # the series was archived after 2022


def save(path, fields) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    data = http_post_form(URL, {**fields, "GeographyTypeId": "3", "exportType": "csv"})
    path.write_bytes(data)
    time.sleep(0.3)
    return True


def slug(s: str) -> str:
    return s.lower().replace(" / ", "_").replace(" ", "_").replace("-", "_")


def main(skip_absorbed: bool) -> None:
    for c in CITIES:
        for table in HISTORICAL_TABLES:
            if save(OUT / table / f"{c['id']}.csv", {"TableId": table, "GeographyId": c["cmhc"]}):
                print("got", table, c["id"])
    if skip_absorbed:
        return
    for c in CITIES:
        for t in ABSORBED_TYPES:
            for y in ABSORBED_YEARS:
                fields = {
                    "TableId": "1.9.1",
                    "GeographyId": c["cmhc"],
                    "ForTimePeriod.Year": str(y),
                    "Frequency": "Annual",
                    "AppliedFilters[0].Key": "dwelling_type_desc_en",
                    "AppliedFilters[0].Value": t,
                }
                save(OUT / "1.9.1" / c["id"] / f"{slug(t)}_{y}.csv", fields)
        print("got 1.9.1", c["id"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-absorbed", action="store_true", help="skip the ~800 per-year new-home price files")
    main(ap.parse_args().skip_absorbed)
