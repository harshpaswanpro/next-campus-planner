"""Read the map extract, check it, and turn it into cities to choose from and squares of student demand."""

import re
from pathlib import Path

import numpy as np
import pandas as pd

KINDS = {"school", "college", "university", "office", "city"}
COLUMNS = ["kind", "osm", "name", "population", "lat", "lon", "state"]
CELL = 0.1  # degrees, about 11 km

GOVERNMENT = re.compile(
    r"\b(?:govt|gvt|gov|government|gp?s|zp|zphs?|mpp|mpps|mpups?|panchayat|municipal|corporation|gups|ghss?|glps|lps|ups|gmps|ghps"
    r"|gmhs|gvhss|adi ?dravidar|kendriya|navodaya|aided|elementary)\b",
    re.I,
)
HOST = re.compile(r"engineer|technolog", re.I)


class DataError(ValueError):
    """The input file is not usable. The message says why."""


def distance(lat1, lon1, lat2, lon2) -> np.ndarray:
    """Straight-line km between every point in the first list (rows) and the second (columns)."""
    a, b = np.radians(np.asarray(lat1, float))[:, None], np.radians(np.asarray(lat2, float))[None]
    dlon = np.radians(np.asarray(lon1, float))[:, None] - np.radians(np.asarray(lon2, float))[None]
    h = np.sin((a - b) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin(dlon / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(h))


def load(path: Path, states: dict) -> pd.DataFrame:
    df = pd.read_csv(path)
    if missing := [c for c in COLUMNS if c not in df.columns]:
        raise DataError(f"{path.name} is missing columns: {', '.join(missing)}")
    if odd := set(df["kind"]) - KINDS:
        raise DataError(f"{path.name} has unknown kinds: {sorted(odd)}")
    if df["osm"].duplicated().any():
        raise DataError(f"{path.name} lists the same map object twice")
    if not (df["lat"].between(5, 20).all() and df["lon"].between(70, 95).all()):
        raise DataError(f"{path.name} has places outside South India")
    df = df[df["state"].isin(states)]
    if absent := set(states) - set(df.loc[df["kind"] == "school", "state"]):
        raise DataError(f"no schools for {', '.join(sorted(absent))}")
    return df.reset_index(drop=True)


def drop_repeats(df: pd.DataFrame) -> pd.DataFrame:
    """The same school is often mapped as a pin and as a building. Keep one per name within about 2 km."""
    key = df["name"].str.lower().str.replace(r"[\W_]+", "", regex=True)
    spot = (df["lat"] * 50).round().astype(int).astype(str) + "/" + (df["lon"] * 50).round().astype(int).astype(str)
    return df[~pd.DataFrame({"k": key, "s": spot}).duplicated()]


def make_cells(places: pd.DataFrame) -> pd.DataFrame:
    """Schools counted per state and 0.1 degree square, placed at the average position of the schools inside."""
    schools = drop_repeats(places[places["kind"] == "school"]).copy()
    schools["private"] = ~schools["name"].str.contains(GOVERNMENT)
    schools["row"], schools["col"] = np.floor(schools["lat"] / CELL), np.floor(schools["lon"] / CELL)
    cells = schools.groupby(["state", "row", "col"]).agg(
        lat=("lat", "mean"), lon=("lon", "mean"), all=("osm", "size"), private=("private", "sum")
    )
    return cells.reset_index().drop(columns=["row", "col"])


def make_cities(places: pd.DataFrame, rules: dict) -> pd.DataFrame:
    cities = places[places["kind"] == "city"].sort_values(["population", "name"], ascending=[False, True]).reset_index(drop=True)
    gap = distance(cities["lat"], cities["lon"], cities["lat"], cities["lon"])
    keep: list[int] = []
    for i in range(len(cities)):  # biggest first, so suburbs and twin cities join the bigger one
        if all(gap[i, j] > rules["city_gap_km"] for j in keep):
            keep.append(i)
    cities = cities.loc[keep, ["name", "state", "lat", "lon"]].reset_index(drop=True)

    offices = drop_repeats(places[places["kind"] == "office"])
    learning = drop_repeats(places[places["kind"].isin(["college", "university"])])
    hosts = learning[(learning["kind"] == "university") | learning["name"].str.contains(HOST)]
    for column, group, reach in (("offices", offices, rules["office_km"]), ("hosts", hosts, rules["host_km"])):
        cities[column] = (distance(cities["lat"], cities["lon"], group["lat"], group["lon"]) <= reach).sum(axis=1)
    return cities
