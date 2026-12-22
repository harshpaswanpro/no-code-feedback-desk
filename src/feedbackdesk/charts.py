"""Two pictures for the README: who really wrote the reports, and loud against neglected."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

INK, SOFT, PLAIN, PICK = "#1b2240", "#66708a", "#aeb8cc", "#d63d2e"


def draw(folder: Path, summary: dict, table: pd.DataFrame) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    funnel = dict(sorted(summary["funnel"].items(), key=lambda kv: -kv[1]))
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.barh(list(funnel), list(funnel.values()), color=[PICK if k == "customer" else PLAIN for k in funnel], height=0.62)
    for i, v in enumerate(funnel.values()):
        ax.text(v + 8, i, f"{v:,}", va="center", color=INK)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_title("Who wrote the year's reports", loc="left", color=INK)
    fig.savefig(folder / "who_wrote.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    rows = table.sort_values("share")
    colours = [PICK if s else PLAIN for s in rows["in_sprint"]]
    fig, axes = plt.subplots(1, 2, figsize=(10, 6), sharey=True)
    for ax, column, title in zip(
        axes, ("share", "waiting"), ("Share of customers who report it", "Reports not fixed after 30 days"), strict=True
    ):
        ax.barh(rows["name"], rows[column], color=colours, height=0.66)
        for i, v in enumerate(rows[column]):
            ax.text(v + rows[column].max() * 0.015, i, f"{v:.1%}" if column == "share" else f"{v:.0%}", va="center", color=INK, fontsize=9)
        ax.set_xticks([])
        ax.spines[["top", "right", "bottom"]].set_visible(False)
        ax.set_title(title, loc="left", color=INK, fontsize=11)
    fig.text(0.98, 0.02, "Red: in the recommended sprint", ha="right", color=SOFT, fontsize=9)
    fig.savefig(folder / "loud_or_neglected.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
