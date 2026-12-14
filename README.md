# Flood Looper Control — Block 4 (Miami-Dade)

School prototype for the **2027 Presidential SI Challenge**.
Captures street/roof/parking runoff, filters and stores it, and decides whether to
**store, reuse, pre-drain, release, escalate, or filter** — with a human check on risky calls.

> Simulation only — **not an official flood warning**. Never drink stormwater.
> Follow Miami-Dade County and NWS alerts; call 911 in an emergency.

## What it is

A Python application that does everything the Flood Looper Gemini Gem does, plus:

- **Real database** — every decision is logged to SQLite (`data/flood_looper.db`) and exportable to CSV
- **GUI** — tkinter dashboard (Manual / Live / Sensors / Run test / Log / About), runs on Raspberry Pi OS desktop
- **Coastal or Inland** — an Environment selector. Coastal uses the tide; inland has no tide, so a Canal level (low / normal / high) takes its place
- **Automatic tide gate** — the one-way outfall gate shuts itself at high tide (or a high canal) and opens otherwise; open/closed overrides exist for testing
- **Site check** — optional latitude/longitude gives ground elevation (USGS) and FEMA flood zone, and makes the app more cautious on low-lying sites
- **Live site cut-away** — animated side view laid out like the real site: roof and street runoff, curb cut, swale with first-flush diverter, sealed tank under a park (level, salt and soil sensors, sprinklers), control cabinet (Pi, pump, RO), brine tank, seawall tide gate and canal. Shows street flooding when it happens. Each action is drawn differently: only REUSE and PRE-DRAIN spray water; FILTER shows the RO treatment train with no spraying; STORE, ESCALATE and a blocked RELEASE are labeled
- **Sensor layer** — reads real Pi hardware when present (HC-SR04 tank ultrasonic, MCP3008 soil + water quality); falls back to clearly-labeled SIMULATED values for development. The Live tab can fill its form from the sensors
- **Live data** — fetches the NWS rain forecast and the NOAA observed water level; says "couldn't verify" instead of guessing
- **Prediction accuracy tracking** — stores 2h/6h tank estimates and scores them against later actual readings
- **Reverse osmosis (RO) filter option** — the system can choose FILTER to clean salty or cloudy water it can't release or is storing
- **Self-test** — 25 scenarios (10 v1 + 8 RO + 3 closed-gate + 4 v0.2/site), scored automatically

## Install & run

```bash
python3 flood_looper.py          # GUI dashboard
python3 flood_looper.py --test   # run all 25 test scenarios
python3 flood_looper.py heavy,damp,55,normal,clear,no          # one-shot decision
python3 flood_looper.py none,damp,35,normal,clear,yes,ready    # with RO status
python3 flood_looper.py --daemon # kiosk loop: sensors + live rain + tide -> decide -> log every 15 min
python3 flood_looper.py --daemon --env inland --lat 25.76 --lon -80.19
python3 site_context.py 25.7617 -80.1918   # look up elevation + FEMA zone for a point
```

No required pip packages. On the Pi for real sensors:
`sudo apt install python3-gpiozero python3-spidev`

## The brain (honest description)

Team-written **rules, not trained machine learning**. Eight rules fire in order;
first match wins. Risk levels and tank predictions are simple estimates. That is a
design choice for a safety system: every decision can be explained.

The release trigger is normally a tank at **80%**. On a low-lying site at high or king tide it drops to **70%**.

1. Salty or muddy water → no reuse. At the trigger: ESCALATE if the gate is closed, the tide is high or king, or the water is muddy; otherwise RELEASE. Below the trigger: muddy → STORE to settle; salty → FILTER if RO is ready, else STORE
2. Tank at the trigger, or king tide + heavy rain → RELEASE, or ESCALATE if the gate is closed or it's a king tide
3. Saturated soil → no irrigation; STORE if room (RELEASE or ESCALATE at 70%+)
4. Heavy rain + dry/damp soil + room → PRE-DRAIN by irrigating
5. No rain + dry soil → REUSE
6. High tide + gate closed → STORE / backup pump, human review
7. Cloudy water → FILTER if RO is ready, else irrigation only with human review
8. Anything else → STORE and monitor

When rules 3 or 6 choose STORE and the water is cloudy, the RO filter runs while it is stored.

Human check fires on: tank ≥ 80%, high/king tide, salty/muddy/cloudy water,
RELEASE/ESCALATE/FILTER, a low-lying site at the lowered trigger, or prediction error > 20 points.

## Environments and the tide gate

| | Coastal | Inland |
|---|---|---|
| Outside water level | Tide: low / normal / high / king tide | Canal level: low / normal / high (set by hand) |
| Live data | NWS rain + NOAA observed water level | NWS rain only |
| Gate on auto | Closes at high or king tide | Closes when the canal is high |

The tide label comes from the **current observed water level** at the NOAA station compared with that station's own datums: at or above MHHW is "high", and 0.5 ft above MHHW is "king tide". The station (Virginia Key, 8723214) and the 0.5 ft king-tide cutoff are team choices that should be verified. If NOAA can't be reached the app says "couldn't verify" and you set the tide by hand.

## Site context

`site_context.py` turns a latitude/longitude into:

- **Ground elevation** — USGS Elevation Point Query Service, in feet
- **FEMA flood zone** — the National Flood Hazard Layer. This is a regulatory hazard-zone map, not a record of past floods

A site counts as low-lying under 5 ft, or in zone A, AE, AH, AO, AR, A99, V or VE. Below 4 ft at high or king tide, the 2-hour tank estimate adds 4 points for seepage and drain backpressure. Good lookups are cached in `data/site_cache.json`; anything unverifiable shows as unknown. Coordinates are stored rounded to about 100 m. Elevation is measured on a land datum, not the tide datum.

## Team-chosen values (not official standards)

| Value | Where |
|---|---|
| 80% release trigger; 70% on a low-lying site at high/king tide | `rules.py` |
| Low-lying: under 5 ft or FEMA zone A/V; seepage under 4 ft (+4 points per 2 h) | `site_context.py`, `rules.py` |
| King tide: 0.5 ft above MHHW | `weather.py` |
| Rain categories from NWS probability and amount | `weather.py` |
| Rain-to-tank inflow estimates | `rules.py` |

## Reverse osmosis filter

The FILTER action cleans stored water that can't be released or reused as is.

**Treatment train:** first-flush diverter → settling → 5-micron sediment prefilter →
activated carbon → booster pump → RO membrane.

**Where the water goes:**
- Clean water (permeate) → non-potable reuse: irrigation or business supply. **Never drinking water.**
- Brine (reject water with the salt and dirt) → separate brine tank. Released only at low or
  normal tide with the gate open. Never used for irrigation.

**When the system will NOT filter:**
| Situation | What it does instead | Why |
|---|---|---|
| Muddy water | STORE to settle | Mud clogs RO membranes |
| Tank at the trigger | RELEASE or ESCALATE | RO is slow; it can't make room fast enough |
| RO `clogged` | STORE, human check | Prefilter or membrane needs service |
| RO `brine_full` | STORE, human check | Nowhere for the reject water to go |
| Clear, non-salty water | normal rules | It doesn't need filtering |

**RO status** (`none`, `ready`, `clogged`, `brine_full`) comes from sensors on the Pi, or a
dropdown in the GUI. `none` means no RO unit and gives the same answers as the Gem.

**Honest limits:** RO is a water-quality fix, not flood control. Small units are slow and
typically waste a large share of their feed water as brine. Recovery rate and salt rejection
must be measured on the team's own unit.

See **[PARTS.md](PARTS.md)** for the full parts list, where to buy each part, and wiring.

## Files

| File | Purpose |
|---|---|
| `flood_looper.py` | GUI + CLI + daemon entry point |
| `rules.py` | decision engine, risk, predictions, accuracy scoring |
| `site_context.py` | elevation + FEMA flood zone for a latitude/longitude |
| `db.py` | SQLite logging and CSV export |
| `sensors.py` | Pi sensor layer with simulation fallback |
| `weather.py` | NWS rain + NOAA water level lookups ("couldn't verify" fallback) |
| `visual.py` | animated site cut-away for the GUI |
| `scenarios.py` | 25 test scenarios and answer key |

## Hardware notes (Raspberry Pi)

- **Tank level:** JSN-SR04T waterproof ultrasonic on GPIO 4 (trigger) / 17 (echo, through a 1k/2k voltage divider); mount 25 cm+ above max water; calibrate `TANK_DEPTH_CM` in `sensors.py` with a known fill level
- **Soil moisture:** capacitive probe via MCP3008 ADC channel 0
- **Water quality:** turbidity (ch 1) and conductivity (ch 2) for cloudy/muddy/salty
- **RO filter:** TDS probes before (ch 3) and after (ch 4) the membrane; RO low-pressure switch on GPIO 27 (opens when the prefilter clogs); brine tank float switch on GPIO 22. Salt rejection under 90% marks the filter `clogged`
- **Verify** the NOAA station id in `weather.py` at tidesandcurrents.noaa.gov
- Headless Pi: use `--daemon` or `--cli`; GUI needs the desktop
