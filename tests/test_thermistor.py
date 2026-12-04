"""Tests for the thermistor conversion."""
import pytest

from analysis.thermistor import adc_to_celsius, adc_to_resistance, resistance_to_celsius


def test_r0_gives_25_celsius():
    # By definition, the thermistor reads R0 at 25 °C.
    assert resistance_to_celsius(10_000) == pytest.approx(25.0)


def test_half_scale_adc_gives_r_fixed():
    # Equal resistances put the middle point at exactly half of 5 V.
    assert adc_to_resistance(1023 / 2) == pytest.approx(10_000)


def test_warmer_means_higher_reading():
    # NTC on the 5 V side: a higher ADC count must mean a higher temperature.
    assert adc_to_celsius(600) > adc_to_celsius(500)
