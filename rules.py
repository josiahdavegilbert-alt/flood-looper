"""Flood Looper decision engine - Block 4, Miami-Dade.
2027 Presidential SI Challenge school prototype. Simulation only, not an official flood warning.
Rules are team-designed heuristics, NOT trained machine learning."""

RISK_LEVELS = ("Low", "Medium", "High")
ACTIONS = ("STORE", "REUSE", "PRE-DRAIN", "RELEASE", "ESCALATE")

# Rain -> estimated tank gain in points per 2 hours (team estimate)
RAIN_INFLOW_2H = {"none": 0, "light": 6, "heavy": 15, "extreme": 25}


def decide(rain, soil, tank, tide, water, salty, gate="open"):
    """Apply the 8 rules in order; return dict with action, why, human_check, risk, rule."""
    tank = float(tank)
    # 1. Salty or muddy water
    if salty or water == "muddy":
        release_ok = tide in ("low", "normal")
        return _res("STORE", f"Salty/muddy water: no reuse. Hold for treatment"
                     + (" (release possible if needed)." if release_ok else "."),
                     True, tank, tide, rain, 1)
    # 2. Tank >= 80% or king tide + heavy rain
    if tank >= 80 or (tide == "king tide" and rain in ("heavy", "extreme")):
        blocked = tide in ("high", "king tide") and gate == "closed"
        if blocked or tide == "king tide":
            return _res("ESCALATE", "Tank full or king tide + heavy rain and release blocked: human oversight.",
                        True, tank, tide, rain, 2)
        return _res("RELEASE", "Tank at/above 80%: make room now.", True, tank, tide, rain, 2)
    # 3. Saturated soil
    if soil == "saturated":
        if tank >= 70:
            return _res("RELEASE", "Saturated soil blocks irrigation and tank nearly full.", True, tank, tide, rain, 3)
        return _res("STORE", "Saturated soil blocks irrigation; tank has room.", False, tank, tide, rain, 3)
    # 4. Heavy rain + dry/damp soil + room
    if rain in ("heavy", "extreme"):
        return _res("PRE-DRAIN", "Heavy rain coming and tank has room: irrigate to make space.",
                    False, tank, tide, rain, 4)
    # 5. No rain + dry soil
    if rain == "none" and soil == "dry":
        return _res("REUSE", "No rain, dry soil: reuse for irrigation or non-potable supply.",
                    False, tank, tide, rain, 5)
    # 6. High tide, gate closed
    if tide == "high" and gate == "closed":
        return _res("STORE", "High tide with gate closed: store or backup pump, human review.",
                    True, tank, tide, rain, 6)
    # 7. Cloudy water
    if water == "cloudy":
        return _res("REUSE", "Cloudy water: irrigation only, flagged for human review.",
                    True, tank, tide, rain, 7)
    # 8. Fallback
    return _res("STORE", "No rule matched: store and keep monitoring.",
                False, tank, tide, rain, 8)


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
    two = tank + gain - out
    six = tank + 3 * gain - 3 * out
    return {"tank_2h": round(min(100, max(0, two)), 1),
            "tank_6h": round(min(100, max(0, six)), 1)}


def accuracy_summary(records):
    """Compare stored predictions with later actual readings.
    records: list of dicts with ts, tank, pred_2h, pred_6h."""
    checked, errors = 0, []
    for i, r in enumerate(records):
        for later in records[i + 1:]:
            dt = (later["ts"] - r["ts"]).total_seconds() / 3600
            if 1.5 <= dt <= 2.5 and r["pred_2h"] is not None:
                checked += 1
                errors.append(abs(later["tank"] - r["pred_2h"]))
                break
    if not checked:
        return {"checked": 0, "mean_error": None, "note": "No comparable readings yet."}
    return {"checked": checked, "mean_error": round(sum(errors) / len(errors), 1),
            "note": "Mean |error| in tank points (2-hour horizon)."}
