# Flood Looper Control — Block 4 (Miami-Dade)

School prototype for the **2027 Presidential SI Challenge**.
Captures street/roof/parking runoff, filters and stores it, and decides whether to
**store, reuse, pre-drain, release, or escalate** — with a human check on risky calls.

> Simulation only — **not an official flood warning**. Never drink stormwater.
> Follow Miami-Dade County and NWS alerts; call 911 in an emergency.

## What it is

A Python application that does everything the Flood Looper Gemini Gem does, plus:

- **Real database** — every decision is logged to SQLite (`data/flood_looper.db`) and exportable to CSV
- **GUI** — tkinter dashboard (Manual / Live / Sensors / Run test / Log / About), runs on Raspberry Pi OS desktop
- **Sensor layer** — reads real Pi hardware when present (HC-SR04 tank ultrasonic, MCP3008 soil + water quality); falls back to clearly-labeled SIMULATED values for development
- **Live data** — fetches NWS rain forecasts and NOAA tide predictions; says "couldn't verify" instead of guessing
- **Prediction accuracy tracking** — stores 2h/6h tank estimates and scores them against later actual readings
- **Self-test** — 10 standard scenarios with the team answer key, scored automatically

## Install & run

```bash
python3 flood_looper.py          # GUI dashboard
python3 flood_looper.py --test   # run the 10-scenario test
python3 flood_looper.py --cli heavy,damp,55,normal,clear,no   # one-shot decision
python3 flood_looper.py --daemon # kiosk loop: sensors -> decide -> log every 15 min
```

No required pip packages. On the Pi for real sensors:
`sudo apt install python3-gpiozero python3-spidev`

## The brain (honest description)

Team-written **rules, not trained machine learning**. Eight rules fire in order;
first match wins. Risk levels and tank predictions are simple estimates. That is a
design choice for a safety system: every decision can be explained.

1. Salty or muddy water → no reuse; STORE for treatment
2. Tank ≥ 80% or king tide + heavy rain → RELEASE, or ESCALATE if tide blocks outflow
3. Saturated soil → no irrigation; STORE if room
4. Heavy rain + dry/damp soil + room → PRE-DRAIN by irrigating
5. No rain + dry soil → REUSE
6. High tide + gate closed → STORE / backup pump, human review
7. Cloudy water → irrigation only, human review
8. Anything else → STORE and monitor

Human check fires on: tank ≥ 80%, high/king tide, salty/muddy/cloudy water,
RELEASE/ESCALATE, or prediction error > 20 points.

## Files

| File | Purpose |
|---|---|
| `flood_looper.py` | GUI + CLI + daemon entry point |
| `rules.py` | decision engine, risk, predictions, accuracy scoring |
| `db.py` | SQLite logging and CSV export |
| `sensors.py` | Pi sensor layer with simulation fallback |
| `weather.py` | NWS + NOAA lookups ("couldn't verify" fallback) |
| `scenarios.py` | 10 test scenarios + answer key |

## Hardware notes (Raspberry Pi)

- **Tank level:** HC-SR04 ultrasonic on GPIO 4 (trigger) / 17 (echo); calibrate `TANK_DEPTH_CM` in `sensors.py` with a known fill level
- **Soil moisture:** capacitive probe via MCP3008 ADC channel 0
- **Water quality:** turbidity (ch 1) and conductivity (ch 2) for cloudy/muddy/salty
- **Verify** the NOAA tide station id in `weather.py` at tidesandcurrents.noaa.gov
- Headless Pi: use `--daemon` or `--cli`; GUI needs the desktop
