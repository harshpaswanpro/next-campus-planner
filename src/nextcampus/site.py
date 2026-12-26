"""Write docs/tool/index.html: one self-contained page where you plant campus flags on a blackboard map."""

import json
import re
from pathlib import Path

import pandas as pd


def rings(path: Path, states: dict, smallest: float = 0.05) -> list[list[tuple[float, float]]]:
    """Outer outlines of the states, as lists of (lon, lat). Small islands and enclaves are left out."""
    out = []
    shapes = pd.read_csv(path)
    for text in shapes.loc[shapes["state"].isin(states), "shape"]:
        for ring in re.findall(r"POLYGON \(\(([^()]*)\)", text):
            points = [tuple(float(v) for v in pair.split()) for pair in ring.split(",")]
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:], strict=False)) / 2
            if abs(area) >= smallest:
                out.append(points)
    if not out:
        raise ValueError(f"{path.name} holds no usable state outlines")
    return out


def page_data(cells: pd.DataFrame, cities: pd.DataFrame, outlines, cfg: dict, summary: dict) -> dict:
    names = list(cfg["states"])
    return {
        "cfg": {k: cfg[k] for k in ("campuses", "open_now", "pull", "must_have", "demand", "states")},
        "cells": [[round(r.lon, 3), round(r.lat, 3), names.index(r.state), int(r.all), int(r.private)] for r in cells.itertuples()],
        "cities": [[r.name, names.index(r.state), r.lon, r.lat, int(r.offices), int(r.hosts)] for r in cities.itertuples(index=False)],
        "outlines": [[round(v, 2) for point in ring for v in point] for ring in outlines],
        "summary": {k: summary[k] for k in ("top_three_share", "runs", "schools_per_100k")},
    }


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("board_template.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
