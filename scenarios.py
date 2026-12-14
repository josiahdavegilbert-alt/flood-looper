"""Test scenarios for Flood Looper (the first ten are the same ones the Gem uses).
Expected actions follow the team answer key. Run test scores the engine against them.
Scenarios 1-10 have no RO unit (v1, matches the Gem). Scenarios 11-18 test the
reverse osmosis FILTER option. Scenarios 19-21 test a closed gate at normal tide.
Scenarios 22-25 cover v0.2/v0.3: a low-lying site at high tide (and the same without
site data), and the two v1 failures where bad water at the trigger used to be released.
Scenarios 26-30 cover v0.4: rain that will fill the tank within 2 hours, and very low
ground at high water."""

SCENARIOS = [
    {"rain": "none", "soil": "dry", "tank": 30, "tide": "normal", "water": "clear", "salty": False, "expected": "REUSE"},
    {"rain": "none", "soil": "saturated", "tank": 90, "tide": "low", "water": "clear", "salty": False, "expected": "RELEASE"},
    {"rain": "heavy", "soil": "damp", "tank": 55, "tide": "normal", "water": "clear", "salty": False, "expected": "PRE-DRAIN"},
    {"rain": "light", "soil": "saturated", "tank": 40, "tide": "low", "water": "clear", "salty": False, "expected": "STORE"},
    {"rain": "none", "soil": "dry", "tank": 60, "tide": "normal", "water": "muddy", "salty": False, "expected": "STORE"},
    {"rain": "heavy", "soil": "saturated", "tank": 70, "tide": "king tide", "water": "clear", "salty": False, "expected": "ESCALATE"},
    {"rain": "light", "soil": "dry", "tank": 50, "tide": "high", "water": "clear", "salty": False, "gate": "closed", "expected": "STORE"},
    {"rain": "none", "soil": "dry", "tank": 85, "tide": "normal", "water": "clear", "salty": False, "expected": "RELEASE"},
    {"rain": "light", "soil": "damp", "tank": 45, "tide": "normal", "water": "cloudy", "salty": False, "expected": "REUSE"},
    {"rain": "none", "soil": "damp", "tank": 35, "tide": "normal", "water": "clear", "salty": True, "expected": "STORE"},
    # --- Reverse osmosis (RO) filter scenarios ---
    {"rain": "none", "soil": "damp", "tank": 35, "tide": "normal", "water": "clear", "salty": True, "ro": "ready", "expected": "FILTER"},
    {"rain": "light", "soil": "dry", "tank": 50, "tide": "high", "water": "clear", "salty": True, "gate": "closed", "ro": "ready", "expected": "FILTER"},
    {"rain": "none", "soil": "damp", "tank": 35, "tide": "normal", "water": "clear", "salty": True, "ro": "clogged", "expected": "STORE"},
    {"rain": "none", "soil": "dry", "tank": 60, "tide": "normal", "water": "muddy", "salty": False, "ro": "ready", "expected": "STORE"},
    {"rain": "light", "soil": "damp", "tank": 45, "tide": "normal", "water": "cloudy", "salty": False, "ro": "ready", "expected": "FILTER"},
    {"rain": "heavy", "soil": "saturated", "tank": 85, "tide": "king tide", "water": "clear", "salty": True, "ro": "ready", "expected": "ESCALATE"},
    {"rain": "none", "soil": "damp", "tank": 40, "tide": "normal", "water": "cloudy", "salty": True, "ro": "brine_full", "expected": "STORE"},
    {"rain": "light", "soil": "damp", "tank": 50, "tide": "high", "water": "clear", "salty": False, "gate": "closed", "ro": "ready", "expected": "STORE"},
    # --- Gate closed at a normal tide: release is impossible ---
    {"rain": "heavy", "soil": "damp", "tank": 81, "tide": "normal", "water": "muddy", "salty": True, "gate": "closed", "ro": "ready", "expected": "ESCALATE"},
    {"rain": "none", "soil": "dry", "tank": 85, "tide": "normal", "water": "clear", "salty": False, "gate": "closed", "expected": "ESCALATE"},
    {"rain": "light", "soil": "saturated", "tank": 75, "tide": "normal", "water": "clear", "salty": False, "gate": "closed", "expected": "ESCALATE"},
    # --- v0.2 / v0.3: site context and bad water at the trigger ---
    {"rain": "none", "soil": "dry", "tank": 72, "tide": "high", "water": "clear", "salty": False, "gate": "open", "elev_relevant": True, "expected": "RELEASE"},
    {"rain": "none", "soil": "dry", "tank": 72, "tide": "high", "water": "clear", "salty": False, "gate": "open", "elev_relevant": False, "expected": "REUSE"},
    {"rain": "none", "soil": "dry", "tank": 85, "tide": "high", "water": "clear", "salty": True, "gate": "open", "ro": "ready", "expected": "ESCALATE"},
    {"rain": "heavy", "soil": "damp", "tank": 81, "tide": "normal", "water": "muddy", "salty": True, "gate": "open", "ro": "ready", "expected": "ESCALATE"},
    # --- v0.4: look ahead, and very low ground ---
    {"rain": "extreme", "soil": "dry", "tank": 70, "tide": "normal", "water": "clear", "salty": False, "gate": "open", "expected": "RELEASE"},
    {"rain": "extreme", "soil": "dry", "tank": 70, "tide": "normal", "water": "clear", "salty": False, "gate": "closed", "expected": "ESCALATE"},
    {"rain": "extreme", "soil": "dry", "tank": 40, "tide": "normal", "water": "clear", "salty": False, "gate": "open", "expected": "PRE-DRAIN"},
    {"rain": "heavy", "soil": "damp", "tank": 50, "tide": "high", "water": "clear", "salty": False, "gate": "open", "elev_relevant": True, "elev_ft": 2.0, "expected": "STORE"},
    {"rain": "heavy", "soil": "damp", "tank": 50, "tide": "high", "water": "clear", "salty": False, "gate": "open", "expected": "PRE-DRAIN"},
]

def run():
    import rules
    results = []
    for i, s in enumerate(SCENARIOS, 1):
        r = dict(s)
        r.pop("expected")
        d = rules.decide(**r)
        results.append({"n": i, "inputs": s, "expected": s["expected"],
                        "got": d["action"], "correct": d["action"] == s["expected"],
                        "detail": d})
    score = sum(x["correct"] for x in results)
    return results, score
