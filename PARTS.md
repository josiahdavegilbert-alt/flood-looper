# Flood Looper — Parts List (classroom model, v0.4)

Parts for a working tabletop model of the site in the GUI cut-away: street and
curb cut, storage tank, park, control cabinet, RO filter, brine tank, tide gate
and canal. Every part matches a pin or channel in `sensors.py`.

Prices were checked on **2026-12-09** and change often. Confirm the price and
stock on the store page before you buy. "Not checked" means I didn't verify a
price for that item.

## 1. Brain (control cabinet)

| Part | Job in Flood Looper | Qty | Where to buy | Price checked |
|---|---|---|---|---|
| Raspberry Pi 4 Model B, 4 GB | Runs `flood_looper.py`, GUI, database | 1 | [Adafruit #4296](https://www.adafruit.com/product/4296) | $120.00, in stock |
| Official Pi power supply 5.1V 3A USB-C | Powers the Pi | 1 | [Adafruit #4298](https://www.adafruit.com/product/4298) | $8.74, in stock |
| microSD card, 32 GB (A1 or better) | Raspberry Pi OS + database | 1 | Any electronics store | Not checked |
| MCP3008 8-channel ADC | Lets the Pi read analog sensors (the Pi has no analog pins) | 1 | [Adafruit #856](https://www.adafruit.com/product/856) | $4.50, in stock |
| Waveshare RPi Relay Board (3 channel) | Switches the 12V pumps and valve | 1 | [Waveshare](https://www.waveshare.com/rpi-relay-board.htm) or [RobotShop](https://www.robotshop.com/products/3-channel-raspberry-relay-board) | $15.99 Waveshare, $16.53 RobotShop |
| 12V DC power supply, 5A, 2.1mm barrel | Powers the pumps and solenoid | 1 | [Adafruit #352](https://www.adafruit.com/product/352) | $24.95, **out of stock** — any UL-listed 12V 5A center-positive supply works |

## 2. Sensors

| Part | Job in Flood Looper | Code pin / channel | Qty | Where to buy | Price checked |
|---|---|---|---|---|---|
| JSN-SR04T waterproof ultrasonic sensor | Tank level ("level sensor") | GPIO 4 trigger, GPIO 17 echo | 1 | Amazon, e.g. [DIYmall listing](https://www.amazon.com/Waterproof-Ultrasonic-JSN-SR04T-Integrated-Transducer/dp/B07FQCNXPP) | Not checked |
| DFRobot Gravity capacitive soil moisture sensor (SEN0193) | Park "soil sensor" | MCP3008 ch 0 | 1 | [DFRobot](https://www.dfrobot.com/product-1385.html) or [DigiKey](https://www.digikey.com/en/products/detail/dfrobot/SEN0193/6588605) | $5.90 |
| DFRobot Gravity analog turbidity sensor (SEN0189) | Clear / cloudy / muddy | MCP3008 ch 1 | 1 | [DFRobot](https://www.dfrobot.com/product-1394.html) or [DigiKey](https://www.digikey.com/en/products/detail/dfrobot/SEN0189/6588606) | $9.90 |
| DFRobot Gravity analog TDS sensor (SEN0244) | Tank "salt sensor" + RO in + RO out | MCP3008 ch 2, 3, 4 | 3 | [DFRobot](https://www.dfrobot.com/product-1662.html) or [DigiKey](https://www.digikey.com/en/products/detail/dfrobot/SEN0244/8019062) | $11.80 each ($11.40 each for 3+) |
| RO low-pressure switch, 1/4" quick connect | Detects a clogged prefilter | GPIO 27 | 1 | [WECO](https://www.wecofilters.com/low-pressure-switch-1-4-port-quick-connect.html) or [iFilters (Hydronix PMP-LPS14)](https://www.ifilters.com/products/ro-booster-pump-pmp-lps14) | $5.49 WECO, $15.50 iFilters |
| Float switch (Littelfuse 59630-1-T-02-A) | "Brine tank full" | GPIO 22 | 1 | DigiKey (search the part number) | About $7.32 |

## 3. Water system

| Part | Job in Flood Looper | Qty | Where to buy | Price checked |
|---|---|---|---|---|
| Small RO system, 75 GPD (sediment + carbon + membrane) | The FILTER action | 1 | [Bulk Reef Supply AquaReady 3-stage](https://www.bulkreefsupply.com/bulk-reverse-osmosis-filters-systems/reverse-osmosis-systems.html), [Aquatic Life Twist-in 4-stage on Amazon](https://www.amazon.com/clp/B0897G8QDV), or [Mikro Alpha at AFW](https://store.afwfilters.com/reverse-osmosis-systems/portable-ro-systems/mikro-alpha-4-stage-portable-reverse-osmosis-system-with-75-gpd-membrane/) | $70.88 BRS, $98.20 Amazon, $129.00 AFW — check stock |
| 12V diaphragm pump, self-priming, ~70 psi max | Pushes tank water into the RO membrane | 1 | [DIYables](https://diyables.io/products/12v-diaphragm-water-pump-self-priming-3.5l-per-min-dc-pump-for-arduino) | $19.99 |
| 12V diaphragm pump (second one) | Tank → sprinklers (REUSE / PRE-DRAIN) | 1 | [DIYables](https://diyables.io/products/12v-diaphragm-water-pump-self-priming-3.5l-per-min-dc-pump-for-arduino) | $19.99 |
| 12V plastic water solenoid valve, 1/2" | Opens the tank outlet for RELEASE | 1 | [Adafruit #997](https://www.adafruit.com/product/997) | $6.95, in stock |
| Swing check valve (flapper, not spring) | The one-way **tide gate** at the seawall | 1 | [Home Depot — Water Source 1-1/2" SPC250](https://www.homedepot.com/p/Water-Source-1-1-2-in-Plastic-Sump-Pump-Check-Valve-SPC250/203449541) | $8.60 |
| Silicone tubing (7 mm ID) + 1/4" RO tubing + hose clamps | Pipes | — | Hardware store | Not checked |
| Clear storage tote or 5-gallon bucket | Storage tank | 1 | Home Depot / Walmart | Not checked |
| Small plastic bin | Canal (with tide water) | 1 | Home Depot / Walmart | Not checked |
| 1-gallon jug | Brine tank | 1 | Any store | Not checked |
| Small bin of soil + plant | Park and soil sensor | 1 | Garden store | Not checked |

## 4. Wiring

| Part | Job | Where to buy | Price checked |
|---|---|---|---|
| Half-size breadboard + jumper wires (male-female) | Connect everything | Adafruit, Micro Center, Amazon | Not checked |
| Resistors: 1kΩ + 2kΩ (echo divider), 10kΩ + 20kΩ (turbidity divider) | Protect the Pi's 3.3V pins | Resistor kit, any store | Not checked |
| Optional: 4-channel logic level converter (BSS138) | Alternative to the echo divider | [Adafruit #757](https://www.adafruit.com/product/757) | $3.95, in stock |

**Checked-price subtotal:** about **$342** using the cheapest checked option for
each part (AquaReady RO, WECO switch, Waveshare relay), before shipping, tax, the
12V supply and the "not checked" items.

## Wiring map (matches `sensors.py`)

| Pi pin | Connects to |
|---|---|
| GPIO 4 | JSN-SR04T TRIG |
| GPIO 17 | JSN-SR04T ECHO **through a 1k/2k divider** (5V → 3.3V) |
| SPI0 (GPIO 8 CE0, 9 MISO, 10 MOSI, 11 SCLK) | MCP3008 |
| MCP3008 ch 0 | Soil moisture sensor |
| MCP3008 ch 1 | Turbidity sensor **through a 10k/20k divider** (its output goes up to 4.5V) |
| MCP3008 ch 2 / 3 / 4 | TDS: tank / RO feed / RO clean output |
| GPIO 27 | RO low-pressure switch (other side to GND) |
| GPIO 22 | Brine float switch (other side to GND) |
| Relay board CH1–CH3 | RO feed pump, sprinkler pump, release solenoid (relay pins per the [Waveshare wiki](https://www.waveshare.com/wiki/RPi_Relay_Board)) |

Power the MCP3008 from the Pi's **3.3V** pin, never 5V. Enable SPI with
`sudo raspi-config` → Interface Options → SPI.

## Things to know before you buy

- **Pump control isn't in the code yet.** v0.4 reads every sensor and makes the decision, but it doesn't switch the relays. Relay output is the next code step.
- **The TDS sensors only read up to 1000 ppm.** That's fine for a salty yes/no in the model, because stormwater reads low and salt water maxes the sensor out. For real brackish water, upgrade to a DFRobot analog EC meter (K=10). Price not checked.
- **RO needs pressure.** These units are rated around 40–60 psi, so the feed pump is required. Gravity alone won't push water through the membrane.
- **The Adafruit solenoid needs at least 3 psi to open.** In a tabletop model, put it after a pump, or lift the tank well above the canal.
- **Use a swing check valve for the tide gate,** not a spring check valve. A spring check needs more pressure than a small model makes.
- **Keep the electronics dry.** Put the Pi, relay board and power supplies in a closed box above the water, and only use 12V or less near water.
- **Use the water only for non-potable reuse.** Never drink the water, even after the RO filter. The model is for non-potable reuse only.
