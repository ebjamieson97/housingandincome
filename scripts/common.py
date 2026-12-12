"""Shared paths and HTTP helpers for the data scripts."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
CACHE = ROOT / "data" / "cache"  # large downloads, not committed
SITE = ROOT / "site"

USER_AGENT = "housing-income-map/0.1 (open data research; python urllib)"

# The 8 census metropolitan areas (CMAs) in StatCan table 11-10-0239.
# geo: the GEO label in 11-10-0239. cmhc: CMHC Housing Market Information Portal METCODE.
CITIES = [
    {"id": "quebec", "t1ff": 11, "name": "Québec", "province": "QC", "geo": "Québec, Quebec", "cmhc": "1400", "lat": 46.8139, "lon": -71.2080},
    {"id": "montreal", "t1ff": 14, "name": "Montréal", "province": "QC", "geo": "Montréal, Quebec", "cmhc": "1060", "lat": 45.5019, "lon": -73.5674},
    {"id": "ottawa", "t1ff": 177, "name": "Ottawa", "province": "ON", "geo": "Ottawa-Gatineau, Ontario/Quebec", "cmhc": "1265", "lat": 45.4215, "lon": -75.6972},
    {"id": "toronto", "t1ff": 19, "name": "Toronto", "province": "ON", "geo": "Toronto, Ontario", "cmhc": "2270", "lat": 43.6532, "lon": -79.3832},
    {"id": "winnipeg", "t1ff": 28, "name": "Winnipeg", "province": "MB", "geo": "Winnipeg, Manitoba", "cmhc": "2680", "lat": 49.8951, "lon": -97.1384},
    {"id": "calgary", "t1ff": 33, "name": "Calgary", "province": "AB", "geo": "Calgary, Alberta", "cmhc": "0140", "lat": 51.0447, "lon": -114.0719},
    {"id": "edmonton", "t1ff": 34, "name": "Edmonton", "province": "AB", "geo": "Edmonton, Alberta", "cmhc": "0340", "lat": 53.5461, "lon": -113.4938},
    {"id": "vancouver", "t1ff": 36, "name": "Vancouver", "province": "BC", "geo": "Vancouver, British Columbia", "cmhc": "2410", "lat": 49.2827, "lon": -123.1207},
]


def http_get(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def http_post_json(url: str, payload, timeout: int = 120):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def http_post_form(url: str, fields: dict[str, str], timeout: int = 120, retries: int = 3) -> bytes:
    body = urllib.parse.urlencode(fields).encode()
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                data=body,
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable")
