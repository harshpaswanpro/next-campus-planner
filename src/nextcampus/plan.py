"""Choose campuses. Reach is the share of South India's students pulled by their best campus."""

from itertools import combinations

import numpy as np
import pandas as pd

from .places import distance


def demand(cells: pd.DataFrame, cfg: dict) -> np.ndarray:
    """Weight of each square. All squares add up to 1."""
    rule = cfg["demand"]
    weight = cells[rule["schools"]].to_numpy(float)
    if rule["fix_mapping"]:
        in_state = cells.groupby("state")[rule["schools"]].transform("sum").to_numpy(float)
        weight = weight / in_state * cells["state"].map(lambda s: cfg["states"][s]["population"]).to_numpy(float)
    income = cells["state"].map(lambda s: cfg["states"][s]["income"]).to_numpy(float)
    weight = weight * income ** rule["income"]
    return weight / weight.sum()


class Board:
    """Distances worked out once, so thousands of plans can be tried quickly."""

    def __init__(self, cells: pd.DataFrame, cities: pd.DataFrame, open_now: list[dict]):
        self.cells, self.cities = cells, cities
        self.to_city = distance(cells["lat"], cells["lon"], cities["lat"], cities["lon"])
        self.to_open = distance(cells["lat"], cells["lon"], [c["lat"] for c in open_now], [c["lon"] for c in open_now]).min(axis=1)

    def allowed(self, rules: dict) -> np.ndarray:
        return ((self.cities["offices"] >= rules["offices"]) & (self.cities["hosts"] >= rules["hosts"])).to_numpy()

    def reach(self, weight: np.ndarray, half_km: float, chosen: list[int]) -> float:
        nearest = np.minimum(self.to_open, self.to_city[:, chosen].min(axis=1)) if chosen else self.to_open
        return float(weight @ 0.5 ** (nearest / half_km))

    def choose(self, weight: np.ndarray, half_km: float, allowed: np.ndarray, count: int) -> list[tuple[int, float]]:
        """One campus at a time: always the city that adds the most reach. Returns (city, reach added)."""
        pull, now, picks = 0.5 ** (self.to_city / half_km), 0.5 ** (self.to_open / half_km), []
        for _ in range(count):
            added = np.where(allowed, weight @ np.maximum(pull - now[:, None], 0), -1.0)
            best = int(added.argmax())
            if added[best] <= 1e-12:
                break
            picks.append((best, float(added[best])))
            now = np.maximum(now, pull[:, best])
        return picks

    def best_set(self, weight: np.ndarray, half_km: float, allowed: np.ndarray, count: int) -> tuple[list[int], float]:
        """Try every possible group of cities. Slow but exact; used to check `choose`."""
        options = np.flatnonzero(allowed)
        best = max(combinations(options, count), key=lambda group: self.reach(weight, half_km, list(group)))
        return [int(i) for i in best], self.reach(weight, half_km, list(best))


def table(board: Board, weight: np.ndarray, cfg: dict) -> pd.DataFrame:
    """Every city as a first new campus, with the reach it takes from campuses already open."""
    half = cfg["pull"]["half_km"]
    pull, now = 0.5 ** (board.to_city / half), 0.5 ** (board.to_open / half)
    out = board.cities.copy()
    out["allowed"] = board.allowed(cfg["must_have"])
    out["added"] = weight @ np.maximum(pull - now[:, None], 0)
    out["taken"] = weight @ np.where(pull > now[:, None], now[:, None], 0)
    return out.sort_values("added", ascending=False).reset_index(drop=True)


def scenarios(board: Board, cfg: dict) -> pd.DataFrame:
    """Plan again under random assumptions, to see which cities keep winning."""
    rule, rng, rows = cfg["scenarios"], np.random.default_rng(cfg["scenarios"]["seed"]), []
    states = list(cfg["states"])
    code = board.cells["state"].map(states.index).to_numpy()
    income = np.array([cfg["states"][s]["income"] for s in states], float)
    base = {k: demand(board.cells, {**cfg, "demand": {"fix_mapping": True, "schools": k, "income": 0.0}}) for k in ("all", "private")}
    # Cities that can never pass are dropped once, which makes every run faster and changes no answer.
    possible = board.allowed({**cfg["must_have"], "offices": rule["offices"][0]})
    small = Board.__new__(Board)
    small.cities, small.to_city, small.to_open = board.cities[possible].reset_index(drop=True), board.to_city[:, possible], board.to_open
    for _ in range(rule["runs"]):
        half, power = rng.uniform(*rule["half_km"]), rng.uniform(*rule["income"])
        offices = int(rng.integers(rule["offices"][0], rule["offices"][1] + 1))
        schools = ("all", "private")[int(rng.integers(2))]
        error = rng.uniform(1 - rule["state_error"], 1 + rule["state_error"], len(states))
        weight = base[schools] * (income**power * error)[code]
        picks = small.choose(weight / weight.sum(), half, small.allowed({**cfg["must_have"], "offices": offices}), cfg["campuses"])
        rows.append(
            {"half_km": round(half, 1), "offices": offices, "income": round(power, 3), "schools": schools}
            | {f"pick_{n}": small.cities["name"][i] for n, (i, _) in enumerate(picks, 1)}
        )
    return pd.DataFrame(rows)
