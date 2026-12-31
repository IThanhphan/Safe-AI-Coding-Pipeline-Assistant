from datetime import datetime, timezone

import pytest

from src.audit.logger import _parse_datetime


def test_parse_iso_datetime():
    value = "2026-12-31T03:25:27.205285+00:00"

    result = _parse_datetime(value)

    assert isinstance(result, datetime)
    assert result.year == 2026
    assert result.tzinfo is not None


def test_parse_datetime_object():
    value = datetime.now(timezone.utc)

    result = _parse_datetime(value)

    assert result == value


def test_parse_none():
    assert _parse_datetime(None) is None


def test_parse_empty_string():
    assert _parse_datetime("   ") is None


def test_parse_invalid_datetime():
    with pytest.raises(ValueError):
        _parse_datetime("invalid-datetime")


def test_parse_utc_z_suffix():
    result = _parse_datetime("2026-12-31T03:25:27Z")

    assert result.tzinfo is not None
    assert result.utcoffset().total_seconds() == 0