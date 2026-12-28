
from src.guard.input_guard import check_input

def test_empty_input_blocked():
    assert not check_input("  ").allowed

def test_normal_input_allowed():
    assert check_input("Please review this Java method").allowed

def test_private_key_blocked():
    assert not check_input("-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----").allowed
