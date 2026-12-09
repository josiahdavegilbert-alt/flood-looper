"""Sensor layer for Flood Looper on Raspberry Pi.

Real hardware is used when present; otherwise SIMULATED values are returned
and clearly labeled. The app never presents a simulated value as a live one.

Suggested wiring (all optional):
  - Tank level: HC-SR04 ultrasonic (gpiozero DistanceSensor, echo=17, trigger=4)
  - Soil moisture: capacitive probe on MCP3008 ADC channel 0 (spidev)
  - Water quality: turbidity + conductivity analog sensors on MCP3008 ch 1-2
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
                cloudy = "cloudy" if turb / 1023.0 > 0.4 else "muddy" if turb / 1023.0 > 0.7 else "clear"
                salty = cond / 1023.0 > 0.5
                return cloudy, salty, "sensor"
        except Exception:
            pass
    return "clear", False, "simulated"


def read_all():
    tank, tank_src = read_tank()
    soil, soil_src = read_soil()
    water, salty, water_src = read_water()
    return {"tank": tank, "soil": soil, "water": water, "salty": salty,
            "sources": {"tank": tank_src, "soil": soil_src, "water": water_src}}
