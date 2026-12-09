"""Ten standard test scenarios for Flood Looper (same ones the Gem uses).
Expected actions follow the team answer key. Run test scores the engine against them."""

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
