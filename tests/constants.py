from datetime import date, datetime

from src.utils.timeutil import TZ

PAST = datetime(2020, 1, 1, tzinfo=TZ)
NOW = datetime(2026, 12, 14, 12, tzinfo=TZ)
START = date(2026, 12, 21)  # Is a Monday, comp ends March 1st
FUTURE = datetime(2999, 12, 25, tzinfo=TZ)
LATER = datetime(2999, 12, 26, tzinfo=TZ)
