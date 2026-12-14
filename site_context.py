"""Site context for Flood Looper: turn a (lat, lon) into elevation + FEMA flood zone.

Named site_context.py on purpose: Python already has a built-in module called
'site', so a file named site.py would never be imported.

Sources (free, no API key):
  USGS Elevation Point Query Service (EPQS)  - ground elevation in feet
  FEMA National Flood Hazard Layer (NFHL)    - regulatory flood HAZARD ZONE
The FEMA layer is a hazard-zone map, not a record of past floods. Past floods at a
site come from this app's own log.

Fails soft: anything that can't be verified comes back as None / "unknown".
Values are never invented. Good lookups are cached in data/site_cache.json so the
Raspberry Pi keeps working offline.

Team-chosen thresholds (not an official standard):
  elevation under 5 ft  -> low-lying site
  FEMA zone A, AE, AH, AO, AR, A99, V or VE -> Special Flood Hazard Area
"""
import json, os, urllib.request

CACHE_PATH = os.path.join(os.path.dirname(__file__), "data", "site_cache.json")
LOW_ELEV_FT = 5.0
HIGH_RISK_ZONES = ("A", "AE", "AH", "AO", "AR", "A99", "V", "VE")

EPQS_URL = "https://epqs.nationalmap.gov/v1/json?x={lon}&y={lat}&wkid=4326&units=Feet"
FEMA_URL = ("https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28/query"
            "?geometry={lon},{lat}&geometryType=esriGeometryPoint&inSR=4326"
            "&spatialRel=esriSpatialRelIntersects&outFields=FLD_ZONE,ZONE_SUBTY&f=json")


def _fetch(url, timeout=6):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "flood-looper-school"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def _elevation_ft(lat, lon):
    """Ground elevation in feet, or None. EPQS returns 0 offshore and a large negative
    number for no data; both count as unknown. Units are passed explicitly because
    leaving them out can return meters."""
    d = _fetch(EPQS_URL.format(lat=lat, lon=lon))
    try:
        v = float(d["value"])
    except Exception:
        return None
    if v == 0 or v <= -1000:
        return None
    return round(v, 2)


def _flood_zone(lat, lon):
    """FEMA flood zone code (for example AE or X), or 'unknown'.
    Exact zone codes are compared, because 'AREA NOT INCLUDED' also starts with A."""
    d = _fetch(FEMA_URL.format(lat=lat, lon=lon))
    try:
        zones = [(f["attributes"].get("FLD_ZONE") or "").strip() for f in d.get("features", [])]
    except Exception:
        return "unknown"
    zones = [z for z in zones if z]
    if not zones:
        return "unknown"
    for z in zones:
        if z.upper() in HIGH_RISK_ZONES:
            return z.upper()
    return zones[0]


def _profile(elev, zone, source):
    relevant = (elev is not None and elev < LOW_ELEV_FT) or zone.upper() in HIGH_RISK_ZONES
    return {"elev_ft": elev, "flood_zone": zone, "elev_relevant": relevant, "source": source}


def _empty(source):
    return _profile(None, "unknown", source)


def _key(lat, lon):
    return f"{lat:.4f},{lon:.4f}"


def _load():
    try:
        with open(CACHE_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def _save(cache):
    try:
        os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
        with open(CACHE_PATH, "w") as f:
            json.dump(cache, f)
    except Exception:
        pass


def get_site_profile(lat, lon, refresh=False):
    """Return dict(elev_ft, flood_zone, elev_relevant, source).
    source is 'live', 'cache', 'cache (offline)', 'invalid coordinates' or
    "couldn't verify"."""
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return _empty("invalid coordinates")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return _empty("invalid coordinates")
    cache = _load()
    key = _key(lat, lon)
    if not refresh and key in cache:
        c = cache[key]
        return _profile(c.get("elev_ft"), c.get("flood_zone", "unknown"), "cache")
    elev, zone = _elevation_ft(lat, lon), _flood_zone(lat, lon)
    if elev is None and zone == "unknown":
        if key in cache:
            c = cache[key]
            return _profile(c.get("elev_ft"), c.get("flood_zone", "unknown"), "cache (offline)")
        return _empty("couldn't verify")
    cache[key] = {"elev_ft": elev, "flood_zone": zone}
    _save(cache)
    return _profile(elev, zone, "live")


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        print("usage: python site_context.py LAT LON   e.g. python site_context.py 25.7617 -80.1918")
    else:
        print(get_site_profile(sys.argv[1], sys.argv[2]))
