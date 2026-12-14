"""Live weather + tide lookups for Flood Looper (Miami-Dade).

Sources: NWS api.weather.gov forecast, NOAA CO-OPS tide predictions.
Fails soft: if anything can't be verified, returns None values and the UI
says "couldn't verify". Values are never invented.

Team-chosen rain thresholds (not an official standard):
  none   < 20% chance and < 0.1 in
  light  0.1 - 0.5 in
  heavy  0.5 - 2 in, or any flood watch/warning
  extreme > 2 in
"""
import json

LAT, LON = 25.7617, -80.1918          # Miami-Dade (Block 4 area), used when no site is given
NOAA_STATION = "8723170"              # VERIFY your local station at tidesandcurrents.noaa.gov
                                       # before relying on tide data. Tide stays tied to this
                                       # station even when the forecast uses other coordinates.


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


def get_tide():
    """Return (tide_label, source) or (None, "couldn't verify")."""
    url = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
           f"?product=predictions&station={NOAA_STATION}&datum=MLLW&units=english"
           "&time_zone=lst_ldt&format=json&interval=hilo&application=flood_looper")
    data = _get(url)
    try:
        preds = data["predictions"]
        for p in preds[:2]:
            if p["type"] == "H":
                return ("high" if float(p["v"]) >= 2.5 else "normal"), \
                       f"NOAA CO-OPS station {NOAA_STATION} (VERIFY station id)"
    except Exception:
        pass
    return None, "couldn't verify"
