"""Convert thermistor ADC readings to temperature using the beta equation."""
import numpy as np

ADC_MAX = 1023        # 10-bit ADC: readings go from 0 to 1023
R_FIXED = 10_000.0    # ohms: the 10k resistor in the divider
R0 = 10_000.0         # ohms: thermistor resistance at 25 °C ("103" marking)
T0 = 298.15           # kelvin: 25 °C
BETA = 3950.0         # kelvin: typical value, assumed (no datasheet)


def adc_to_resistance(raw, r_fixed=R_FIXED):
    """Thermistor resistance from the ADC count (thermistor on the 5 V side)."""
    raw = np.asarray(raw, dtype=float)
    return r_fixed * (ADC_MAX / raw - 1.0)


def resistance_to_celsius(r, r0=R0, t0=T0, beta=BETA):
    """Beta equation: 1/T = 1/T0 + ln(R/R0)/beta. Returns °C."""
    r = np.asarray(r, dtype=float)
    inv_t = 1.0 / t0 + np.log(r / r0) / beta
    return 1.0 / inv_t - 273.15


def adc_to_celsius(raw):
    """Full chain: ADC count -> resistance -> °C."""
    return resistance_to_celsius(adc_to_resistance(raw))
