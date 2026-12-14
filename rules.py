"""Flood Looper decision engine - Block 4, Miami-Dade.
2027 Presidential SI Challenge school prototype. Simulation only, not an official flood warning.
Rules are team-designed heuristics, NOT trained machine learning.
v0.2: bad (salty/muddy) water at the trigger no longer releases at high tide or when muddy; a human decides.
v0.3: optional site context. On a low-lying site the 80% trigger drops to 70% at high or king tide.
v0.4: looks ahead and uses elevation more fully:
  - the trigger also fires when the tank is projected to reach 90% within 2 hours (rain inflow),
  - very low ground (under 3 ft) at high water is treated as saturated (the water table is at the surface),
  - the 2-hour estimate and the decision share one inflow formula.
Without site data (no elevation) the elevation rules do nothing."""

RISK_LEVELS = ("Low", "Medium", "High")
ACTIONS = ("STORE", "REUSE", "PRE-DRAIN", "RELEASE", "ESCALATE", "FILTER")

# Team-chosen heuristics (not official standards)
LOW_SITE_LIMIT = 70      # tank % trigger at high/king tide on a low-lying site (normally 80)
PROJECTED_LIMIT = 90     # act now if the tank is projected to reach this % within 2 hours
SEEP_ELEV_FT = 4.0       # below this elevation, high water adds groundwater/backpressure inflow
SEEP_POINTS_2H = 4       # extra tank points per 2 hours from that seepage
VERY_LOW_FT = 3.0        # below this at high/king tide the water table is at the surface

# Reverse osmosis (RO) unit status values
#   none       - no RO unit installed (v1 behaviour, matches the Gem)
#   ready      - prefilter pressure OK, membrane OK, brine tank has room
#   clogged    - prefilter/membrane needs service (pressure drop or poor salt rejection)
#   brine_full - brine (reject) tank is full, so the RO unit cannot run
RO_STATES = ("none", "ready", "clogged", "brine_full")

# Rain -> estimated tank gain in points per 2 hours (team estimate)
RAIN_INFLOW_2H = {"none": 0, "light": 6, "heavy": 15, "extreme": 25}

FILTER_WHY = ("Run RO filter: sediment + carbon prefilter, then membrane. "
              "Clean water to non-potable reuse; brine to brine tank.")


def _ro_reason(ro):
    return {"none": "no RO unit installed", "clogged": "RO filter needs service",
            "brine_full": "brine tank full"}.get(ro, "RO not available")


def inflow_2h(rain, soil, tide, elev_ft=None):
    """Estimated tank gain in points over the next 2 hours (team estimate)."""
    gain = RAIN_INFLOW_2H.get(rain, 0)
    if soil == "saturated":
        gain += 4
    if tide in ("high", "king tide"):
        gain += 3
        if elev_ft is not None and elev_ft < SEEP_ELEV_FT:
            gain += SEEP_POINTS_2H
    return gain


def decide(rain, soil, tank, tide, water, salty, gate="open", ro="none",
           elev_relevant=False, elev_ft=None):
    """Apply the rules in order; return dict with action, why, human_check, risk, rule.

    elev_relevant: True when the site is low-lying or in a FEMA high-risk zone. At high or
    king tide the release trigger then drops from 80% to 70%.
    elev_ft: ground elevation in feet, or None when unknown. Under 3 ft at high or king tide
    the soil counts as saturated. Leaving both at their defaults changes nothing."""
    tank = float(tank)
    tidal = tide in ("high", "king tide")
    low_site = bool(elev_relevant) and tidal
    note = ""
    if elev_ft is not None and elev_ft < VERY_LOW_FT and tidal and soil != "saturated":
        soil = "saturated"
        note = " (Very low ground at high water: the water table is at the surface, so the soil is treated as saturated.)"
    limit = LOW_SITE_LIMIT if low_site else 80
    projected = tank + inflow_2h(rain, soil, tide, elev_ft)
    at_trigger = tank >= limit or projected >= PROJECTED_LIMIT
    d = _decide(rain, soil, tank, tide, water, salty, gate, ro, limit, at_trigger)
    if low_site and tank >= limit:
        d["risk"] = "High"
        d["human_check"] = True
        if tank < 80 and d["rule"] in (1, 2):
            d["why"] += " (Low-lying site at high tide: 70% trigger used.)"
    elif at_trigger and tank < limit and d["rule"] in (1, 2):
        d["risk"] = "High"
        d["human_check"] = True
        d["why"] += f" (Projected to reach {min(100, round(projected))}% within 2 hours.)"
    if note:
        d["why"] += note
    return d


def _decide(rain, soil, tank, tide, water, salty, gate, ro, limit, at_trigger):
    """FILTER is only chosen when ro == "ready", the water needs cleaning (salty or cloudy),
    and the tank is not at its trigger (RO is slow, so it never replaces releasing a nearly
    full tank)."""
    ro_ok = ro == "ready"
    # Release is impossible when the tide gate is closed, or at a king tide
    # (canal water is higher than the outfall, so the one-way gate stays shut).
    blocked = gate == "closed" or tide == "king tide"
    trig = f"tank at {limit}%+ or filling fast"

    # 1. Salty or muddy water
    if salty or water == "muddy":
        if at_trigger:
            if blocked or tide == "high":
                return _res("ESCALATE", f"Bad water, {trig}, and the tide/gate limits release: human oversight.",
                            True, tank, tide, rain, 1)
            if water == "muddy":
                return _res("ESCALATE", f"Muddy water, {trig}: RO cannot treat it fast enough and releasing it pollutes the canal. Human decides.",
                            True, tank, tide, rain, 1)
            return _res("RELEASE", f"Bad water, {trig}: release now, RO is too slow to make room.",
                        True, tank, tide, rain, 1)
        if water == "muddy":
            return _res("STORE", "Muddy water: let it settle first. Mud clogs RO membranes.",
                        True, tank, tide, rain, 1)
        if ro_ok:
            return _res("FILTER", "Salty water. " + FILTER_WHY, True, tank, tide, rain, 1)
        release_ok = tide in ("low", "normal") and gate == "open"
        return _res("STORE", f"Salty water: no reuse. Hold for treatment ({_ro_reason(ro)})"
                    + (", release possible if needed." if release_ok else "."),
                    True, tank, tide, rain, 1)
    # 2. Tank at its trigger / filling fast, or king tide + heavy rain
    if at_trigger or (tide == "king tide" and rain in ("heavy", "extreme")):
        if blocked or tide == "king tide":
            return _res("ESCALATE", f"Tank at {limit}%+, filling fast, or king tide + heavy rain, and the gate can't release: human oversight.",
                        True, tank, tide, rain, 2)
        return _res("RELEASE", f"Tank at {limit}%+ or filling fast: make room now.", True, tank, tide, rain, 2)
    # 3. Saturated soil
    if soil == "saturated":
        if tank >= 70:
            if blocked:
                return _res("ESCALATE", "Saturated soil, tank nearly full and the gate can't release: human oversight.",
                            True, tank, tide, rain, 3)
            return _res("RELEASE", "Saturated soil blocks irrigation and tank nearly full.", True, tank, tide, rain, 3)
        return _store(water, ro_ok, "Saturated soil blocks irrigation; tank has room.", False, tank, tide, rain, 3)
    # 4. Heavy rain + dry/damp soil + room
    if rain in ("heavy", "extreme"):
        return _res("PRE-DRAIN", "Heavy rain coming and tank has room: irrigate to make space.",
                    False, tank, tide, rain, 4)
    # 5. No rain + dry soil
    if rain == "none" and soil == "dry" and water == "clear":
        return _res("REUSE", "No rain, dry soil: reuse for irrigation or non-potable supply.",
                    False, tank, tide, rain, 5)
    # 6. High tide, gate closed (cannot release)
    if tide == "high" and gate == "closed":
        return _store(water, ro_ok, "High tide with gate closed: store or backup pump, human review.",
                      True, tank, tide, rain, 6)
    # 7. Cloudy water
    if water == "cloudy":
        if ro_ok:
            return _res("FILTER", "Cloudy water. " + FILTER_WHY, True, tank, tide, rain, 7)
        return _res("REUSE", "Cloudy water: irrigation only, flagged for human review.",
                    True, tank, tide, rain, 7)
    # 5b. No rain + dry soil (clear-water check moved above so cloudy goes to rule 7)
    if rain == "none" and soil == "dry":
        return _res("REUSE", "No rain, dry soil: reuse for irrigation or non-potable supply.",
                    False, tank, tide, rain, 5)
    # 8. Fallback
    return _res("STORE", "No rule matched: store and keep monitoring.",
                False, tank, tide, rain, 8)


def _store(water, ro_ok, why, check, tank, tide, rain, rule):
    """STORE, upgraded to FILTER when stored water is cloudy and RO is ready."""
    if water == "cloudy" and ro_ok:
        return _res("FILTER", "Storing cloudy water. " + FILTER_WHY, True, tank, tide, rain, rule)
    return _res("STORE", why, check, tank, tide, rain, rule)


def _res(action, why, check, tank, tide, rain, rule):
    if tank >= 80 or tide == "king tide":
        risk = "High"
    elif tank >= 50 or rain in ("heavy", "extreme") or tide == "high":
        risk = "Medium"
    else:
        risk = "Low"
    return {"action": action, "why": why, "human_check": check, "risk": risk, "rule": rule}


def predict(tank, rain, soil, tide, action, elev_ft=None):
    """Simple trend estimate of tank % at +2h and +6h. NOT trained ML.
    Uses the same inflow estimate as decide(), so the forecast and the decision agree."""
    gain = inflow_2h(rain, soil, tide, elev_ft)
    out = 0
    if action in ("REUSE", "PRE-DRAIN"):
        out = 8
    elif action == "RELEASE":
        out = 20
    elif action == "FILTER":
        out = 3   # small RO units are slow: quality fix, not flood control
    two = tank + gain - out
    six = tank + 3 * gain - 3 * out
    return {"tank_2h": round(min(100, max(0, two)), 1),
            "tank_6h": round(min(100, max(0, six)), 1)}


def accuracy_summary(records):
    """Compare stored predictions with later actual readings.
    records: list of dicts with ts, mode, tank, pred_2h, pred_6h (any order).
    Manual test readings are skipped: they are separate made-up scenarios, not
    one tank changing over time, so comparing them would give a fake error."""
    records = sorted((r for r in records if r.get("mode", "") != "MANUAL"),
                     key=lambda r: r["ts"])           # oldest first
    checked, errors = 0, []
    for i, r in enumerate(records):
        for later in records[i + 1:]:
            dt = (later["ts"] - r["ts"]).total_seconds() / 3600
            if 1.5 <= dt <= 2.5 and r["pred_2h"] is not None:
                checked += 1
                errors.append(abs(later["tank"] - r["pred_2h"]))
                break
    if not checked:
        return {"checked": 0, "mean_error": None,
                "note": "Needs Live or Pi-sensor readings about 2 hours apart. Manual tests are not compared."}
    return {"checked": checked, "mean_error": round(sum(errors) / len(errors), 1),
            "note": "Mean |error| in tank points (2-hour horizon)."}
