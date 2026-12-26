"""nextcampus run        rebuild results/, assets/ and docs/tool/index.html from data/"""

import argparse
import json
import logging
import sys
from pathlib import Path

import pandas as pd
import yaml

from . import charts, places, plan, site

log = logging.getLogger("nextcampus")


def pins_as_they_are(cfg: dict) -> dict:
    return {**cfg, "demand": {**cfg["demand"], "fix_mapping": False, "income": 0.0}}


def run(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    spots = places.load(root / "data" / "places.csv", cfg["states"])
    cells = places.make_cells(spots)
    cities = places.make_cities(spots, cfg["must_have"])
    board = plan.Board(cells, cities, cfg["open_now"])
    log.info("%s places, %s squares, %s cities", len(spots), len(cells), len(cities))

    half, allowed, count = cfg["pull"]["half_km"], board.allowed(cfg["must_have"]), cfg["campuses"]
    weight = plan.demand(cells, cfg)
    picks = board.choose(weight, half, allowed, count)
    _, exact = board.best_set(weight, half, allowed, count)
    naive = board.choose(plan.demand(cells, pins_as_they_are(cfg)), half, allowed, count)
    draws = plan.scenarios(board, cfg)
    ranks = [c for c in draws if c.startswith("pick_")]
    top = (pd.concat([draws[c] for c in ranks]).value_counts() / len(draws)).round(4)
    name = cities["name"]
    counted = cells.groupby("state")["all"].sum()
    summary = {
        "schools": int(counted.sum()),
        "cities": len(cities),
        "cities_that_pass": int(allowed.sum()),
        "schools_per_100k": {s: round(float(counted[s]) / (v["population"] * 10), 1) for s, v in cfg["states"].items()},
        "reach_now": round(board.reach(weight, half, []), 4),
        "plan": {
            "picks": [{"city": name[i], "added": round(gain, 4)} for i, gain in picks],
            "reach": round(board.reach(weight, half, [i for i, _ in picks]), 4),
            "best_possible": round(exact, 4),
        },
        "pins_as_they_are": {
            "picks": [name[i] for i, _ in naive],
            "true_reach": round(board.reach(weight, half, [i for i, _ in naive]), 4),
        },
        "runs": len(draws),
        "top_three_share": top[top >= 0.01].to_dict(),
        "first_pick_share": draws["pick_1"].value_counts(normalize=True).round(4).to_dict(),
    }

    results = root / "results"
    results.mkdir(exist_ok=True)
    plan.table(board, weight, cfg).round(4).to_csv(results / "cities.csv", index=False)
    draws.to_csv(results / "scenarios.csv", index=False)
    (results / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    outlines = site.rings(root / "data" / "states.csv", cfg["states"])
    charts.draw(root / "assets", summary, board, weight, outlines, cfg)
    site.write_page(root / "docs" / "tool" / "index.html", site.page_data(cells, cities, outlines, cfg, summary))
    log.info("next: %s", ", ".join(p["city"] for p in summary["plan"]["picks"]))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nextcampus", description=__doc__)
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(args.root)
    except (places.DataError, FileNotFoundError, ValueError) as error:
        log.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
