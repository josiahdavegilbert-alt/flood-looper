"""Flood Looper decision engine - Block 4, Miami-Dade.
2027 Presidential SI Challenge school prototype. Simulation only, not an official flood warning.
Rules are team-designed heuristics, NOT trained machine learning.
v0.2: bad (salty/muddy) water at 80%+ no longer releases at high tide or when muddy; a human decides."""

RISK_LEVELS = ("Low", "Medium", "High")
ACTIONS = ("STORE", "REUSE", "PRE-DRAIN", "RELEASE", "ESCALATE", "FILTER")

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


def decide(rain, soil, tank, tide, water, salty, gate="open", ro="none"):
    """Apply the rules in order; return dict with action, why, human_check, risk, rule.

    ro: reverse osmosis unit status (see RO_STATES). FILTER is only chosen when
    ro == "ready", the water needs cleaning (salty or cloudy), and the tank is
    below 80% (RO is slow, so it never replaces releasing a nearly full tank)."""
    tank = float(tank)
    ro_ok = ro == "ready"
    # Release is impossible when the tide gate is closed, or at a king tide
    # (canal water is higher than the outfall, so the one-way gate stays shut).
    blocked = gate == "closed" or tide == "king tide"

    # 1. Salty or muddy water
    if salty or water == "muddy":
        if tank >= 80:
            if blocked or tide == "high":
                return _res("ESCALATE", "Bad water, tank 80%+ and the tide/gate limits release: human oversight.",
                            True, tank, tide, rain, 1)
            if water == "muddy":
                return _res("ESCALATE", "Muddy water, tank 80%+: RO cannot treat it fast enough and releasing it pollutes the canal. Human decides.",
                            True, tank, tide, rain, 1)
            return _res("RELEASE", "Bad water and tank 80%+: release now, RO is too slow to make room.",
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
    # 2. Tank >= 80% or king tide + heavy rain
    if tank >= 80 or (tide == "king tide" and rain in ("heavy", "extreme")):
        if blocked or tide == "king tide":
            return _res("ESCALATE", "Tank 80%+ or king tide + heavy rain, and the gate can't release: human oversight.",
                        True, tank, tide, rain, 2)
        return _res("RELEASE", "Tank at/above 80%: make room now.", True, tank, tide, rain, 2)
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


def predict(tank, rain, soil, tide, action):
    """Simple trend estimate of tank % at +2h and +6h. NOT trained ML."""
    gain = RAIN_INFLOW_2H.get(rain, 0)
    if soil == "saturated":
        gain += 4
    if tide in ("high", "king tide"):
        gain += 3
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
