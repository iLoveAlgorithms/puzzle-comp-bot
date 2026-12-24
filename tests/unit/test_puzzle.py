from datetime import datetime

from src.repos.puzzle import Puzzle
from src.utils.timeutil import TZ

NOW = datetime.now(TZ)


def test_parse_id_sanity_check():
    p = Puzzle("W3_Logic", "https://hi.com.au", "forty-two", "Tim", None, NOW)
    assert p.week == 3
    assert p.type == "Logic"
