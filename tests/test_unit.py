"""Unit tests: pure conversion logic, no DB or HTTP."""
import pytest
from app import celsius_to_fahrenheit


@pytest.mark.parametrize("celsius,fahrenheit", [
    (0, 32.0),
    (100, 212.0),
    (-40, -40.0),
    (37, 98.6),
    (-273.15, -459.67),
])
def test_celsius_to_fahrenheit(celsius, fahrenheit):
    assert celsius_to_fahrenheit(celsius) == fahrenheit
