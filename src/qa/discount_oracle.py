
from datetime import date
from math import floor

HOLIDAYS = {(1, 1), (4, 30), (5, 1), (9, 2)}

def calculate_discount(order_value: int, order_date: date) -> int:
    if order_value < 0:
        raise ValueError("Order value cannot be negative.")
    if order_value < 1_000_000:
        rate = 0.0
    elif order_value < 5_000_000:
        rate = 0.05
    elif order_value < 10_000_000:
        rate = 0.10
    else:
        rate = 0.15

    if order_value >= 1_000_000 and (order_date.month, order_date.day) in HOLIDAYS:
        rate += 0.05  # Assumption: +5 percentage points.
    rate = min(rate, 0.18)
    return floor(order_value * rate)

def run_discount_oracle_tests() -> list[dict]:
    cases = [
        ("below_1m", 999_999, date(2026, 2, 1), 0),
        ("at_1m", 1_000_000, date(2026, 2, 1), 50_000),
        ("at_5m", 5_000_000, date(2026, 2, 1), 500_000),
        ("at_10m", 10_000_000, date(2026, 2, 1), 1_500_000),
        ("holiday_1m", 1_000_000, date(2026, 1, 1), 100_000),
        ("holiday_cap", 10_000_000, date(2026, 1, 1), 1_800_000),
    ]
    results = []
    for name, amount, day, expected in cases:
        actual = calculate_discount(amount, day)
        results.append({"case": name, "expected": expected, "actual": actual, "passed": actual == expected})
    try:
        calculate_discount(-1, date(2026, 1, 1))
        negative_passed = False
    except ValueError:
        negative_passed = True
    results.append({"case": "negative_value", "expected": "ValueError", "actual": "ValueError" if negative_passed else "no error", "passed": negative_passed})
    return results
