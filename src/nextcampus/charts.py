"""Two pictures for the README: the mapping gap, and the plan."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, BOARD, NEW = "#22302b", "#6d7a74", "#2f6b57", "#c2571a"


def draw(folder: Path, summary: dict, board, weight, outlines, cfg: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    rates = dict(sorted(summary["schools_per_100k"].items(), key=lambda kv: -kv[1]))
    fig, ax = plt.subplots(figsize=(8, 3.1))
    ax.barh(list(rates), list(rates.values()), color=[NEW if s == "Kerala" else BOARD for s in rates], height=0.62)
    for i, v in enumerate(rates.values()):
        ax.text(v + 0.5, i, f"{v:.1f}", va="center", color=INK)
    ax.invert_yaxis()
    ax.set_title("Schools on the map per 100,000 people", loc="left", color=INK)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xticks([])
    fig.savefig(folder / "mapping_gap.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.6, 7.6))
    for ring in outlines:
        ax.plot([p[0] for p in ring], [p[1] for p in ring], color="#a9b4af", linewidth=0.9)
    ax.scatter(board.cells["lon"], board.cells["lat"], s=weight * 9000, color=BOARD, alpha=0.4, linewidths=0, label="Students (weighted)")
    for campus in cfg["open_now"]:
        ax.scatter(campus["lon"], campus["lat"], marker="s", s=60, color=INK, zorder=3)
        ax.annotate(campus["city"], (campus["lon"], campus["lat"]), xytext=(8, 5), textcoords="offset points", color=INK)
    for n, pick in enumerate(summary["plan"]["picks"], 1):
        city = board.cities.set_index("name").loc[pick["city"]]
        ax.scatter(city["lon"], city["lat"], marker="^", s=130, color=NEW, edgecolor="white", zorder=4)
        ax.annotate(f"{n}. {pick['city']}", (city["lon"], city["lat"]), xytext=(9, 5), textcoords="offset points", color=NEW, weight="bold")
    ax.set_title("Open now (squares) and the next three (triangles)", loc="left", color=INK)
    ax.set_xlim(73.4, 85.2)
    ax.set_ylim(7.9, 20)
    ax.set_aspect(1.03)
    ax.axis("off")
    fig.text(0.98, 0.02, "Map data © OpenStreetMap contributors", ha="right", fontsize=7, color=SOFT)
    fig.savefig(folder / "plan.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
