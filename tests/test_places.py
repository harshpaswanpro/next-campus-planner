import pandas as pd
import pytest

from nextcampus.places import GOVERNMENT, DataError, distance, drop_repeats, load, make_cells, make_cities

RULES = {"offices": 1, "office_km": 25, "hosts": 1, "host_km": 30, "city_gap_km": 30}


def spots(rows):
    return pd.DataFrame(rows, columns=["kind", "osm", "name", "population", "lat", "lon", "state"])


GOOD = [
    ("school", "node/1", "Hill School", None, 13.0, 77.0, "Karnataka"),
    ("city", "node/2", "Big", 900, 13.0, 77.0, "Karnataka"),
]


def save(tmp_path, rows):
    path = tmp_path / "places.csv"
    spots(rows).to_csv(path, index=False)
    return path


def test_distance_matches_a_known_pair():
    # Bengaluru to Chennai is about 290 km in a straight line
    assert distance([12.9716], [77.5946], [13.0827], [80.2707])[0, 0] == pytest.approx(290, abs=3)


def test_good_file_loads(tmp_path):
    assert len(load(save(tmp_path, GOOD), {"Karnataka": {}})) == 2


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (("shop", "node/9", "x", None, 13.0, 77.0, "Karnataka"), "unknown kinds"),
        (("school", "node/1", "again", None, 13.0, 77.0, "Karnataka"), "same map object twice"),
        (("school", "node/9", "x", None, 51.5, 0.1, "Karnataka"), "outside South India"),
    ],
)
def test_bad_rows_are_refused(tmp_path, row, message):
    with pytest.raises(DataError, match=message):
        load(save(tmp_path, [*GOOD, row]), {"Karnataka": {}})


def test_a_state_without_schools_is_refused(tmp_path):
    with pytest.raises(DataError, match="no schools for Kerala"):
        load(save(tmp_path, GOOD), {"Karnataka": {}, "Kerala": {}})


def test_same_school_mapped_twice_counts_once():
    df = spots(
        [
            ("school", "node/1", "St. Mary's School", None, 13.001, 77.001, "Karnataka"),
            ("school", "way/1", "St Marys School", None, 13.002, 77.002, "Karnataka"),
            ("school", "node/2", "St. Mary's School", None, 14.0, 77.0, "Karnataka"),
        ]
    )
    assert len(drop_repeats(df)) == 2


def test_names_in_other_scripts_are_not_merged():
    df = spots(
        [
            ("school", "node/1", "ಶಾಲೆ", None, 13.001, 77.001, "Karnataka"),
            ("school", "node/2", "பள்ளி", None, 13.001, 77.001, "Karnataka"),
        ]
    )
    assert len(drop_repeats(df)) == 2


@pytest.mark.parametrize("name", ["Govt High School", "GHSS Kollam", "ZP School", "Z.P. school (Zphs)"])
def test_government_names(name):
    assert GOVERNMENT.search(name)


@pytest.mark.parametrize("name", ["Delhi Public School", "Groups Academy", "Upsala School"])
def test_other_names(name):
    assert not GOVERNMENT.search(name)


def test_cells_keep_every_school():
    df = spots([("school", f"node/{i}", f"School {i}", None, 13 + i / 50, 77.0, "Karnataka") for i in range(20)])
    cells = make_cells(df)
    assert cells["all"].sum() == 20 and len(cells) > 1


def test_suburb_joins_the_bigger_city():
    df = spots(
        [
            *GOOD,
            ("city", "node/3", "Suburb", 100, 13.1, 77.1, "Karnataka"),
            ("city", "node/4", "Far", 50, 15.0, 77.0, "Karnataka"),
            ("office", "node/5", "Soft Ltd", None, 13.05, 77.0, "Karnataka"),
            ("college", "node/6", "City Engineering College", None, 13.05, 77.0, "Karnataka"),
            ("college", "node/7", "Arts College", None, 13.05, 77.0, "Karnataka"),
        ]
    )
    cities = make_cities(df, RULES).set_index("name")
    assert list(cities.index) == ["Big", "Far"]
    assert cities.loc["Big", ["offices", "hosts"]].tolist() == [1, 1]
    assert cities.loc["Far", ["offices", "hosts"]].tolist() == [0, 0]
