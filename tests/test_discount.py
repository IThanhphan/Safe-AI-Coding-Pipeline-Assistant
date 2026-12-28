
from src.qa.discount_oracle import run_discount_oracle_tests

def test_discount_oracle_cases():
    results = run_discount_oracle_tests()
    assert all(case["passed"] for case in results)
