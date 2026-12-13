"""Plot mutually exclusive first-attempt outcomes from analyze_g4_failures.py."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

OUTCOMES = [
    ("solved", "Solved", "#138477"),
    ("unsolved", "Finished, unsolved", "#95C9CC"),
    ("timeout", "Timeout", "#496799"),
    ("context_limit", "Context limit", "#A59BCE"),
    ("protocol", "Protocol error", "#D95A32"),
    ("interrupted", "Interrupted", "#D5DBE1"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    with (root / "summary.csv").open() as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 9 and all(sum(int(r[k]) for k, _, _ in OUTCOMES) == 150 for r in rows)
    fig, ax = plt.subplots(figsize=(12.5, 7.2))
    fig.subplots_adjust(left=0.215, right=0.969, bottom=0.18, top=0.76)
    fig.text(
        0.04,
        0.91,
        "At 25% KV retention, protocol errors end nearly half of first attempts",
        fontsize=18,
        weight="bold",
        color="#162A41",
    )
    fig.text(
        0.04,
        0.855,
        "AgentKV  /  Qwen3.5-9B  /  NVIDIA L4     •     50 AppWorld tasks × 3 seeds per row     •     120 s shared budget",
        fontsize=11,
        color="#486078",
    )
    labels = {"never": "Never", "fixed": "Fixed @ 4", "dynamic": "Dynamic"}
    for i, r in enumerate(rows):
        y = i + (i // 3) * 0.65
        ax.text(-3, y, labels[r["policy"]], va="center", ha="right", fontsize=11, color="#21354F")
        if i % 3 == 1:
            ax.text(
                -25,
                y,
                r["retention_pct"] + "%",
                va="center",
                ha="right",
                fontsize=15,
                weight="bold",
                color="#21354F",
            )
        start = 0
        for key, _, color in OUTCOMES:
            count = int(r[key])
            ax.barh(y, count, left=start, color=color, height=0.77)
            if count >= 7:
                ax.text(
                    start + count / 2,
                    y,
                    str(count),
                    ha="center",
                    va="center",
                    color="#10263F"
                    if key in ("context_limit", "unsolved", "interrupted")
                    else "white",
                    fontsize=10,
                    weight="bold",
                )
            start += count
    ax.set(xlim=(0, 150), ylim=(9.95, -0.65), yticks=[], xticks=range(0, 151, 25))
    ax.tick_params(length=0, colors="#52667C")
    ax.spines[:].set_visible(False)
    fig.legend(
        handles=[Patch(facecolor=color, label=label) for _, label, color in OUTCOMES],
        ncol=6,
        loc="upper left",
        bbox_to_anchor=(0.032, 0.833),
        frameon=False,
        columnspacing=1.6,
        handlelength=1.2,
        fontsize=10,
    )
    fig.text(
        0.04,
        0.082,
        "Each bar counts 150 first attempts. Protocol error means four consecutive execution or action failures.",
        color="#334C64",
        fontsize=10.5,
    )
    fig.text(
        0.04,
        0.04,
        "Interruptions remain in the denominator. An unsolved finish failed offline scoring. Small segments are unlabeled.",
        color="#52667C",
        fontsize=10,
    )
    for extension in ("png", "pdf"):
        fig.savefig(
            root / ("first-attempt-outcomes." + extension), dpi=180, metadata={"Creator": "COMET"}
        )


if __name__ == "__main__":
    main()
