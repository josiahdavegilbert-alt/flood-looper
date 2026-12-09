"""Sensor layer for Flood Looper on Raspberry Pi.

Real hardware is used when present; otherwise SIMULATED values are returned
and clearly labeled. The app never presents a simulated value as a live one.

Suggested wiring (all optional):
  - Tank level: HC-SR04 ultrasonic (gpiozero DistanceSensor, echo=17, trigger=4)
  - Soil moisture: capacitive probe on MCP3008 ADC channel 0 (spidev)
  - Water quality: turbidity + conductivity analog sensors on MCP3008 ch 1-2
  - RO filter: TDS probes before (ch 3) and after (ch 4) the membrane,
    prefilter pressure switch (GPIO 27, closed = clogged),
    brine tank float switch (GPIO 22, closed = full)
Tank geometry constants are team estimates - calibrate with a known fill."""
import random

TANK_DEPTH_CM = 120.0      # distance sensor to empty bottom
TANK_MAX_L = 1000.0        # full volume
SENSOR_OFF_CM = 5.0        # dead zone at the sensor


def _have(module):
    try:
        __import__(module)
        return True
    except Exception:
        return False


def read_tank():
    """Return (percent 0-100, source)."""
    if _have("gpiozero"):
        try:
            from gpiozero import DistanceSensor
            ds = DistanceSensor(echo=17, trigger=4, max_distance=2)
            d_cm = (ds.distance * 100) or 0
            ds.close()
            if d_cm < SENSOR_OFF_CM:
                return 100.0, "sensor"
            frac = 1 - min(d_cm / TANK_DEPTH_CM, 1.0)
            return round(frac * 100, 1), "sensor"
        except Exception:
            pass
    return round(random.uniform(35, 65), 1), "simulated"


def read_soil():
    """Return (dry|damp|saturated, source)."""
    if _have("spidev"):
        try:
            import spidev
            spi = spidev.SpiDev()
            spi.open(0, 0)
            raw = _mcp3008(spi, 0)
            spi.close()
            if raw is not None:
                frac = raw / 1023.0
                return ("saturated" if frac > 0.75 else "damp" if frac > 0.4 else "dry"), "sensor"
        except Exception:
            pass
    return random.choice(["dry", "damp", "saturated"]), "simulated"


def _mcp3008(spi, ch):
    r = spi.xfer2([1, (8 + ch) << 4, 0])
    v = ((r[1] & 3) << 8) | r[2]
    return v if v not in (0, 1023) else None


def read_water():
    """Return (clear|cloudy|muddy, salty bool, source)."""
    if _have("spidev"):
        try:
            import spidev
            spi = spidev.SpiDev()
            spi.open(0, 0)
            turb = _mcp3008(spi, 1)
            cond = _mcp3008(spi, 2)
            spi.close()
            if turb is not None and cond is not None:
                t = turb / 1023.0
                cloudy = "muddy" if t > 0.7 else "cloudy" if t > 0.4 else "clear"
                salty = cond / 1023.0 > 0.5
                return cloudy, salty, "sensor"
        except Exception:
            pass
    return "clear", False, "simulated"


MIN_SALT_REJECTION = 0.90   # membrane should remove at least 90% of dissolved solids


def read_ro():
    """Return (ro_status, detail dict, source). See rules.RO_STATES."""
    if _have("gpiozero") and _have("spidev"):
        try:
            from gpiozero import Button
            import spidev
            clog = Button(27, pull_up=True); brine = Button(22, pull_up=True)
            clogged, full = clog.is_pressed, brine.is_pressed
            clog.close(); brine.close()
            spi = spidev.SpiDev(); spi.open(0, 0)
            tds_in, tds_out = _mcp3008(spi, 3), _mcp3008(spi, 4)
            spi.close()
            rej = None
            if tds_in and tds_out is not None:
                rej = round(1 - tds_out / tds_in, 2)
            detail = {"salt_rejection": rej, "prefilter_clogged": clogged, "brine_full": full}
            if full:
                return "brine_full", detail, "sensor"
            if clogged or (rej is not None and rej < MIN_SALT_REJECTION):
                return "clogged", detail, "sensor"
            return "ready", detail, "sensor"
        except Exception:
            pass
    return "ready", {"salt_rejection": None, "prefilter_clogged": False, "brine_full": False}, "simulated"


def read_all():
    tank, tank_src = read_tank()
    soil, soil_src = read_soil()
    water, salty, water_src = read_water()
    ro, ro_detail, ro_src = read_ro()
    return {"tank": tank, "soil": soil, "water": water, "salty": salty,
            "ro": ro, "ro_detail": ro_detail,
            "sources": {"tank": tank_src, "soil": soil_src, "water": water_src, "ro": ro_src}}
