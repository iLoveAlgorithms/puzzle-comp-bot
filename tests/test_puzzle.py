from datetime import datetime

from src.repos.puzzle import Puzzle


def create(id):
    return Puzzle(id, "https://i.am/img.png", "42", "John Doe", None, datetime.now())


def test_parse_id_to_puzzle():
    p = create("W3_Logic")
    assert p.week == 3
    assert p.type == "Logic"
