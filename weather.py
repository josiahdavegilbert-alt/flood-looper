"""Live weather + tide lookups for Flood Looper (Miami-Dade).

Sources: NWS api.weather.gov forecast, NOAA CO-OPS observed water level + datums.
Fails soft: if anything can't be verified, returns None values and the UI
says "couldn't verify". Values are never invented.

Team-chosen rain thresholds (not an official standard):
  none   < 20% chance and < 0.1 in
  light  0.1 - 0.5 in
  heavy  0.5 - 2 in, or any flood watch/warning
  extreme > 2 in

Tide labels come from the CURRENT observed water level compared with the station's own
datums (all in feet above MLLW):
  low        at or below MLW (mean low water)
  normal     between MLW and MHHW
  high       at or above MHHW (mean higher-high water)
  king tide  KING_ABOVE_MHHW_FT or more above MHHW   <- team-chosen, adjust it
"""
import json

LAT, LON = 25.7617, -80.1918          # Miami-Dade (Block 4 area), used when no site is given
NOAA_STATION = "8723214"              # Virginia Key, FL: current observed water levels.
                                       # VERIFY at tidesandcurrents.noaa.gov before relying on it.
                                       # Tide stays tied to this station even when the forecast
                                       # uses other coordinates.
KING_ABOVE_MHHW_FT = 0.5              # team-chosen cutoff for a king tide

API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
MDAPI = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations"


def _get(url, headers=None, timeout=8):
    try:
        import urllib.request
        req = urllib.request.Request(url, headers=headers or {"User-Agent": "flood-looper-school (contact: team)"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def get_forecast(lat=None, lon=None):
    """Return dict(rain, pop, qpf_in, alerts, source) or None if unverifiable.
    lat/lon are optional; the default is the Block 4 point above."""
    lat = LAT if lat is None else float(lat)
    lon = LON if lon is None else float(lon)
    pts = _get(f"https://api.weather.gov/points/{lat},{lon}")
    if not pts:
        return None
    url = pts["properties"].get("forecast")
    fc = _get(url) if url else None
    if not fc:
        return None
    periods = fc["properties"]["periods"][:2]
    pop = max((p.get("probabilityOfPrecipitation", {}).get("value") or 0) for p in periods)
    qpf = sum((p.get("quantityOfPrecipitation", {}).get("value") or 0) for p in periods)  # metric mm
    qpf_in = round(qpf / 25.4, 2)
    alerts = _get(f"https://api.weather.gov/alerts/active?point={lat},{lon}")
    has_flood_alert = False
    if alerts:
        for a in alerts.get("features", []):
            if "flood" in a["properties"]["event"].lower():
                has_flood_alert = True
    rain = map_rain(pop, qpf_in, has_flood_alert)
    return {"rain": rain, "pop": pop, "qpf_in": qpf_in,
            "flood_alert": has_flood_alert,
            "source": f"NWS api.weather.gov, point {lat},{lon}"}


def map_rain(pop, qpf_in, flood_alert=False):
    if qpf_in > 2:
        return "extreme"
    if qpf_in >= 0.5 or flood_alert:
        return "heavy"
    if qpf_in >= 0.1 or (pop is not None and pop >= 20):
        return "light"
    return "none"


def _datums(station):
    """Return (MHHW, MLW) in feet above MLLW, or None."""
    d = _get(f"{MDAPI}/{station}/datums.json?units=english&datum=MLLW")
    try:
        vals = {x["name"]: float(x["value"]) for x in d["datums"]}
        return vals["MHHW"], vals["MLW"]
    except Exception:
        return None


def _observed_level(station):
    """Latest observed water level in feet above MLLW, or None."""
    d = _get(f"{API}?product=water_level&application=flood_looper&station={station}"
             "&date=latest&datum=MLLW&units=english&time_zone=lst_ldt&format=json")
    try:
        return float(d["data"][-1]["v"])
    except Exception:
        return None


def classify_tide(level, mhhw, mlw):
    """Turn a water level and the station's datums into low / normal / high / king tide."""
    if level >= mhhw + KING_ABOVE_MHHW_FT:
        return "king tide"
    if level >= mhhw:
        return "high"
    if level <= mlw:
        return "low"
    return "normal"


def get_tide():
    """Return (tide_label, source) or (None, "couldn't verify")."""
    datums = _datums(NOAA_STATION)
    level = _observed_level(NOAA_STATION)
    if datums is None or level is None:
        return None, "couldn't verify"
    mhhw, mlw = datums
    return (classify_tide(level, mhhw, mlw),
            f"NOAA CO-OPS station {NOAA_STATION}, observed {level:.2f} ft MLLW (VERIFY station id)")
