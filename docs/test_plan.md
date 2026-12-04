# Test Plan: Temperature Sensor Calibration

## Objective
Measure the temperature error of a DHT11 module and a 10 kΩ NTC thermistor
against a reference thermometer, fit a linear correction for each, and check
whether the corrected sensors meet the accuracy goals below.

## Equipment
- Elegoo UNO R3, DHT11 module (digital pin 2), 10 kΩ NTC thermistor in a
  voltage divider with a 10 kΩ 1% resistor (analog pin A0)
- Reference: ThermoMaven HT04 digital thermometer, spec ±0.3 °C.
  Ice-point check on 2026-12-03 read 0.3 °C (two trials), within spec.
- Mac running daq/logger.py (readings every 2 s)

## Test points
| Point | Target temp | Method |
|---|---|---|
| 1 | ~4 °C | Sensors and probe in the fridge |
| 2 | ~14 °C | Cool spot or sealed bag in cool water |
| 3 | ~22 °C | Room air, away from heater and sunlight |
| 4 | ~35 °C | Sealed bag in warm tap water (max 45 °C) |

## Procedure (each point)
1. Place the sensors and the reference probe together, within ~2 cm.
2. Start the logger with a labelled output file, e.g. `data/point1_fridge.csv`.
3. Wait until the reference changes by less than 0.2 °C over 2 minutes
   (thermal equilibrium).
4. Log for a further 2 minutes. Record the reference reading at the start
   and end of that window.
5. Note any problems (drift, condensation, nan readings).

## Analysis
- Sensor value at each point = mean of the readings in the 2-minute window.
- Sensor noise = standard deviation of those readings.
- Reference value = mean of the start and end readings.
- Fit a linear correction (reference vs. sensor) for each sensor using points
  1, 3 and 4. Use point 2 as a check point not included in the fit.
- Report the error at every point before and after correction.

## Acceptance criteria (decided before testing)
- DHT11, after correction: |error| ≤ 1.0 °C at all points
- Thermistor, after correction: |error| ≤ 0.5 °C at all points
- Note: the reference's own ±0.3 °C limits how small an error can be
  demonstrated.

## Safety
- Only the sensors and the reference probe go in the fridge or water.
  The Arduino, breadboard and Mac stay dry and outside.
- Sensors in water are sealed in a zip bag with the wires exiting above the
  waterline. Check the bag for leaks with water before adding the sensors.
- Warm water: tap water only, below 45 °C. No boiling water or stove.
- Unplug USB before changing any wiring.
- When taking sensors out of the fridge, let them warm up in the sealed bag
  before powering up again, to avoid condensation.
