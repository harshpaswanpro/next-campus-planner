import copy

import numpy as np
import pandas as pd
import pytest

from nextcampus.plan import Board, demand, scenarios, table


@pytest.fixture
def small(cfg):
    """Two states. A has 90 mapped schools and few people; B has 10 mapped schools and many people."""
    cells = pd.DataFrame(
        {
            "state": ["A", "B", "B"],
            "lat": [10.0, 14.0, 14.2],
            "lon": [77.0, 77.0, 77.0],
            "all": [90, 6, 4],
            "private": [50, 5, 0],
        }
    )
    cities = pd.DataFrame(
        {
            "name": ["Alpha", "Beta", "Bare"],
            "state": ["A", "B", "B"],
            "lat": [10.0, 14.0, 14.2],
            "lon": [77.0] * 3,
            "offices": [20, 20, 0],
            "hosts": [5, 5, 5],
        }
    )
    cfg = copy.deepcopy(cfg)
    cfg["states"] = {"A": {"population": 10, "income": 100}, "B": {"population": 90, "income": 300}}
    cfg["open_now"], cfg["campuses"] = [{"city": "Far", "lat": 19.0, "lon": 73.0}], 1
    cfg["scenarios"]["runs"] = 20
    return Board(cells, cities, cfg["open_now"]), cells, cfg


def test_weights_follow_people_not_pins(small):
    _, cells, cfg = small
    assert demand(cells, cfg) == pytest.approx([0.1, 0.54, 0.36])


def test_pins_as_they_are(small):
    _, cells, cfg = small
    cfg["demand"]["fix_mapping"] = False
    assert demand(cells, cfg) == pytest.approx([0.9, 0.06, 0.04])


def test_income_weight(small):
    _, cells, cfg = small
    cfg["demand"]["income"] = 1.0
    assert demand(cells, cfg)[0] == pytest.approx(1 / 28)


def test_the_correction_changes_the_answer(small):
    board, cells, cfg = small
    allowed = board.allowed(cfg["must_have"])
    fixed = board.choose(demand(cells, cfg), 75, allowed, 1)[0][0]
    cfg["demand"]["fix_mapping"] = False
    raw = board.choose(demand(cells, cfg), 75, allowed, 1)[0][0]
    assert (board.cities["name"][fixed], board.cities["name"][raw]) == ("Beta", "Alpha")


def test_must_haves_block_a_city(small):
    board, _, cfg = small
    assert board.allowed(cfg["must_have"]).tolist() == [True, True, False]


def test_reach_halves_with_distance(small):
    board, *_ = small
    weight = np.array([1.0, 0, 0])
    assert board.reach(weight, 75, [0]) == pytest.approx(1)
    gap = board.to_city[0, 1]
    assert board.reach(weight, gap, [1]) == pytest.approx(0.5)


def test_added_reach_adds_up(small):
    board, cells, cfg = small
    weight, allowed = demand(cells, cfg), board.allowed(cfg["must_have"])
    picks = board.choose(weight, 75, allowed, 2)
    total = board.reach(weight, 75, []) + sum(gain for _, gain in picks)
    assert total == pytest.approx(board.reach(weight, 75, [i for i, _ in picks]))


def test_a_city_is_never_picked_twice(small):
    board, cells, cfg = small
    picks = [i for i, _ in board.choose(demand(cells, cfg), 75, board.allowed(cfg["must_have"]), 3)]
    assert len(picks) == len(set(picks)) == 2


def test_no_city_passes(small):
    board, cells, cfg = small
    assert board.choose(demand(cells, cfg), 75, np.zeros(3, bool), 2) == []


def test_table_is_sorted(small):
    board, cells, cfg = small
    out = table(board, demand(cells, cfg), cfg)
    assert out["added"].is_monotonic_decreasing and (out["taken"] >= 0).all()


def test_scenarios_repeat(small):
    board, _, cfg = small
    first = scenarios(board, cfg)
    assert len(first) == 20 and first.equals(scenarios(board, cfg))
