from datetime import date, timedelta

from src.utils.timeutil import get_next_date, time_error
from tests.constants import NOW


def test_time_error():
    before = NOW - timedelta(days=1)
    assert time_error(before, NOW) == "New time must be in the future!"
    later = NOW + timedelta(days=1)
    assert time_error(later, later) == "No modification to time given!"
    assert time_error(later, NOW) is None


def test_get_next_date():
    assert get_next_date("31/12") == date(2026, 12, 31)
    assert get_next_date("13/12") == date(2027, 12, 13)
    assert get_next_date("1/1") == date(2027, 1, 1)
    assert get_next_date("blah") is None
    assert get_next_date("12/13") is None
