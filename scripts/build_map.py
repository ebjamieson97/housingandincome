"""Build the map of Canada the website draws: province outlines and city positions, already projected.

Source: Natural Earth 1:50m admin-1 states and provinces (lakes cut out), public domain.
Projection: Lambert conformal conic (standard parallels 49N and 77N, central meridian 95W), the usual look for
maps of Canada. The website draws these flat x/y coordinates directly, so no map tiles are needed.

Output: site/data/canada.json
"""
from __future__ import annotations

import json
import math

from common import CACHE, CITIES, SITE, http_get

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
       "ne_50m_admin_1_states_provinces_lakes.geojson")

R_KM = 6371.0
PHI1, PHI2, PHI0, LAM0 = (math.radians(v) for v in (49.0, 77.0, 63.0, -95.0))
N = math.log(math.cos(PHI1) / math.cos(PHI2)) / math.log(math.tan(math.pi / 4 + PHI2 / 2) / math.tan(math.pi / 4 + PHI1 / 2))
F = math.cos(PHI1) * math.tan(math.pi / 4 + PHI1 / 2) ** N / N
RHO0 = F / math.tan(math.pi / 4 + PHI0 / 2) ** N
UNITS_PER_KM = 0.2  # Canada is about 1,100 units wide


def project(lon: float, lat: float) -> list[float]:
    rho = F / math.tan(math.pi / 4 + math.radians(lat) / 2) ** N
    theta = N * (math.radians(lon) - LAM0)
    x = R_KM * rho * math.sin(theta) * UNITS_PER_KM
    y = R_KM * (RHO0 - rho * math.cos(theta)) * UNITS_PER_KM
    return [round(x, 2), round(y, 2)]


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    src = CACHE / "ne_50m_admin_1_lakes.geojson"
    if not src.exists():
        src.write_bytes(http_get(URL))
    world = json.loads(src.read_text(encoding="utf-8"))
    features = []
    xs, ys = [], []
    for f in world["features"]:
        p = f["properties"]
        if p.get("iso_a2") != "CA":
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        out_polys = []
        for poly in polys:
            rings = [[project(lon, lat) for lon, lat, *_ in ring] for ring in poly]
            for ring in rings:
                xs += [c[0] for c in ring]
                ys += [c[1] for c in ring]
            out_polys.append(rings)
        features.append({
            "type": "Feature",
            "properties": {"id": p["postal"], "name": p["name"]},
            "geometry": {"type": "MultiPolygon", "coordinates": out_polys},
        })
    if len(features) != 13:
        raise SystemExit(f"expected 13 provinces and territories, found {len(features)}")
    out = {
        "attribution": "Province outlines: Natural Earth (public domain)",
        "bounds": [[min(xs), min(ys)], [max(xs), max(ys)]],
        "provinces": {"type": "FeatureCollection", "features": features},
        "cities": {c["id"]: project(c["lon"], c["lat"]) for c in CITIES},
    }
    path = SITE / "data" / "canada.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size // 1024} KB), bounds {out['bounds']}")


if __name__ == "__main__":
    main()
