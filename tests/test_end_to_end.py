"""Runs the real data once and checks the files people will open."""

import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

from nextcampus.__main__ import main, run

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("build")
    shutil.copytree(ROOT / "data", root / "data")
    shutil.copy(ROOT / "config.yml", root)
    return root, run(root)


def test_step_by_step_plan_is_the_best_possible(built):
    _, summary = built
    assert summary["plan"]["reach"] == pytest.approx(summary["plan"]["best_possible"], rel=0.02)


def test_correcting_the_map_matters(built):
    _, summary = built
    assert summary["plan"]["reach"] > summary["pins_as_they_are"]["true_reach"] + 0.05
    assert not set(summary["pins_as_they_are"]["picks"]) & {p["city"] for p in summary["plan"]["picks"]}


def test_published_results_match_the_code(built):
    _, summary = built
    saved = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    assert saved == json.loads(json.dumps(summary))


def test_results_files(built):
    root, summary = built
    cities = pd.read_csv(root / "results" / "cities.csv")
    assert len(cities) == summary["cities"] and cities["allowed"].sum() == summary["cities_that_pass"]
    assert len(pd.read_csv(root / "results" / "scenarios.csv")) == summary["runs"]
    assert all((root / "assets" / f).stat().st_size > 5000 for f in ("mapping_gap.png", "plan.png"))


def test_page_is_one_file_with_valid_data(built):
    root, summary = built
    page = (root / "docs" / "tool" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"const D=(.*);\n", page).group(1))
    assert sum(c[3] for c in data["cells"]) == summary["schools"]
    assert len(data["cities"]) == summary["cities"] and len(data["outlines"]) >= 5
    assert not re.search(r"<(script|link(?! rel=\"canonical\")|img)[^>]+(src|href)=", page)
    assert "OpenStreetMap" in page


def test_missing_data_gives_a_clean_error(tmp_path):
    shutil.copy(ROOT / "config.yml", tmp_path)
    assert main(["run", "--root", str(tmp_path)]) == 1
