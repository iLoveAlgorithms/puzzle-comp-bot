from datetime import date, datetime

import pytest

from src.comp import Comp, Status
from src.utils.timeutil import TZ

START = date(2026, 12, 21)  # Is a Monday, comp ends March 1st


def at(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=TZ)


def test_comp_without_setup():
    assert Comp().status is Status.INACTIVE


@pytest.mark.parametrize(
    "today, expected",
    [
        (at(2026, 12, 14), Status.UPCOMING),  # before comp starts
        (at(2026, 12, 21), Status.ACTIVE),  # first day of comp
        (at(2027, 2, 28), Status.ACTIVE),  # last day of comp
        (at(2027, 3, 1), Status.CONCLUDED),  # first day after comp finishes
    ],
)
def test_status(freeze, today, expected):
    freeze(today)
    comp = Comp()
    comp.start("T3", START)
    assert comp.status is expected


@pytest.mark.parametrize(
    "today, expected",
    [
        (at(2026, 12, 14), 0),  # before comp starts
        (at(2026, 12, 21), 1),  # first day should be week 1
        (at(2026, 12, 27), 1),  # Sunday of week 1
        (at(2026, 12, 28), 2),  # Increments on Monday week 2
        (at(2027, 2, 28), 10),  # Last day of comp
        (at(2027, 3, 1), 11),  # After comp finishes
        (at(2027, 3, 7), 11),  # After comp finishes
    ],
)
def test_week(freeze, today, expected):
    freeze(today)
    comp = Comp()
    comp.start("T3", START)
    assert comp.week() == expected


def test_week_error(freeze):
    freeze(at(2026, 12, 28))  # Week 2 Monday
    comp = Comp()
    assert comp.week_error(1) == "No comp running!"  # comp not started
    comp.start("T3", START)
    assert comp.week_error(11) == "Invalid week!"  # default is 10 weeks long
    assert comp.week_error(2) is None
    assert comp.week_error(3) is None
    assert comp.week_error(10) is None


def test_release_datetime(freeze):
    freeze(at(2026, 12, 14))
    comp = Comp()
    assert comp.release_datetime(1, "Logic") is None
    comp.start("T3", START)
    assert comp.release_datetime(1, "Logic") == datetime(
        2026, 12, 21, 17, tzinfo=TZ
    )  # Monday
    assert comp.release_datetime(2, "Cryptic") == datetime(
        2026, 12, 30, 17, tzinfo=TZ
    )  # Wednesday
    assert comp.release_datetime(1, "Crossword") is None


def test_persistence_on_restart(freeze):
    freeze(at(2026, 12, 14))
    Comp().start("T3", START)
    Comp._instance = None  # simulate bot restarting
    reloaded = Comp()
    assert reloaded.name == "T3"
    assert reloaded.start_date == START
