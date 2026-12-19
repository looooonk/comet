"""Regenerate the L4 presentation figures from the team grid and follow-up counts."""

import csv
from functools import cache
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "documents/records/qwen9b"
OUTPUT = RECORDS / "figures/presentation"
METHODS = ("streamingllm", "rkv", "agentkv")
RETENTIONS = (25, 50, 75, 90)


@cache
def read_counts():
    counts = {}
    for source in (RECORDS / "l4-g2-test50/team-grid.csv", OUTPUT / "additional-counts.csv"):
        with source.open(newline="") as handle:
            for row in csv.DictReader(handle):
                key = (
                    row["method"],
                    int(row["retention_pct"]),
                    row["policy"],
                    int(row.get("seconds", 120)),
                )
                if key in counts or int(row["task_seed_pairs"]) != 150:
                    raise ValueError(f"Duplicate condition or unexpected denominator for {key}")
                oracle = int(row["oracle_successes"])
                counts[key] = {"oracle": oracle}
                if row["first_successes"]:
                    counts[key]["first"] = int(row["first_successes"])
    return counts


def score(method, retention, policy, metric="oracle", seconds=120):
    return read_counts()[method, retention, policy, seconds][metric]


BLACK = "#121417"
GRAY = "#58616E"
GRID = "#DFE4EB"
COLORS = ["#E8710A", "#1A73E8", "#9334E6"]
NAMES = ["StreamingLLM", "R-KV", "AgentKV"]
STYLE = {
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "text.color": BLACK,
    "axes.labelcolor": BLACK,
    "xtick.color": GRAY,
    "ytick.color": GRAY,
    "font.size": 13,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.spines.bottom": False,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "axes.axisbelow": True,
}


def save(f, name):
    f.savefig(OUTPUT / (name + ".png"), dpi=288, facecolor="white")
    plt.close(f)


def headline():
    f = plt.figure(figsize=(6.05, 3.95))
    ax = f.add_axes([0.24, 0.185, 0.72, 0.765])
    v = [score("agentkv", 50, k) for k in ["never", "fixed", "dynamic"]] + [
        score("full", 100, "never")
    ]
    y = [3.4, 2.4, 1.4, 0]
    ax.barh(y, v, color=[GRAY, COLORS[0], COLORS[2], BLACK], height=0.55)
    ax.set_yticks(y, ["Never", "Fixed @ 4", "Dynamic", "Full cache"], fontsize=14, color=BLACK)
    ax.tick_params(pad=8)
    ax.set_xlim(0, 42)
    ax.set_xticks([0, 10, 20, 30, 40])
    ax.grid(axis="x", color=GRID)
    ax.axhline(0.68, color=GRID, lw=1)
    for pos, num in zip(y, v):
        ax.text(num + 1, pos, str(num), fontsize=16, weight="bold", va="center")
    ax.set_xlabel("Successful runs out of 150", labelpad=7)
    save(f, "headline")


def fixed_trigger_comparison():
    f = plt.figure(figsize=(10, 5.625))
    f.text(
        0.061, 0.86, "When did an earlier rebuild help?", size=27, weight="bold", color="#08090A"
    )
    f.add_artist(Rectangle((0.062, 0.80), 0.876, 0.002, transform=f.transFigure, fc=GRID))
    f.text(0.062, 0.72, "Successful runs out of 150", size=14)
    for x, label, fill in [(0.596, "After 4 calls", "white"), (0.794, "After 2 calls", BLACK)]:
        f.add_artist(
            Line2D(
                [x],
                [0.735],
                marker="o",
                markersize=9,
                mec=BLACK,
                mew=1.8,
                mfc=fill,
                transform=f.transFigure,
            )
        )
        f.text(x + 0.018, 0.72, label, size=13)
    for i, (method, name, color) in enumerate(zip(METHODS, NAMES, COLORS)):
        ax = f.add_axes([0.145 + 0.282 * i, 0.165, 0.233, 0.425])
        ax.set_xlim(-4, 51)
        ax.set_ylim(-0.5, 3.5)
        ax.set_xticks([0, 15, 30, 45])
        ax.grid(axis="x", color=GRID)
        ax.set_yticks(range(4), [f"{p}%" for p in RETENTIONS] if i == 0 else [])
        ax.tick_params(pad=8)
        if i == 0:
            ax.set_ylabel("KV retained", labelpad=5)
        ax.set_title(name, color=color, weight="bold", size=16, pad=8)
        for j, p in enumerate(RETENTIONS):
            before = score(method, p, "fixed")
            after = score(method, p, "fixed2")
            # Stagger nearby markers vertically so ties remain visible.
            offset = 0.115 if abs(after - before) < 4 else 0
            ax.plot([before, after], [j + offset, j - offset], c=color, lw=1.4 if offset else 2.4)
            ax.plot(before, j + offset, "o", ms=8, mec=color, mew=2, mfc="white")
            ax.plot(after, j - offset, "o", ms=7, mec=color, mfc=color)
            if after - before >= 10:
                ax.text(
                    (after + before) / 2,
                    j + 0.23,
                    f"+{after - before}",
                    ha="center",
                    weight="bold",
                    color=color,
                    size=14,
                )
    save(f, "fixed")


def retention_curves():
    f = plt.figure(figsize=(9.25, 4.36))
    palette = [BLACK, COLORS[0], COLORS[1], COLORS[2]]
    styles = ["-", "--", "-", "-."]
    symbols = ["o", "s", "D", "^"]
    handles = [
        Line2D([], [], color=c, ls=ls, marker=mk, markersize=5, lw=2)
        for c, ls, mk in zip(palette, styles, symbols)
    ]
    f.legend(
        handles,
        ["Never", "Fixed @ 4", "Fixed @ 2", "Dynamic"],
        loc="upper center",
        bbox_to_anchor=(0.537, 1.008),
        ncol=4,
        frameon=False,
        fontsize=12,
    )
    for i, m in enumerate(METHODS):
        for row, metric in enumerate(["oracle", "first"]):
            ax = f.add_axes([0.163 + i * 0.284, 0.535 - row * 0.399, 0.244, 0.294])
            ax.set_xlim(21, 94)
            ax.set_ylim(-4, 52)
            ax.set_yticks([0, 25, 50], ["0", "25", "50"] if i == 0 else [])
            ax.grid(axis="y", color=GRID, lw=0.85)
            ax.set_xticks(RETENTIONS, [str(p) + "%" for p in RETENTIONS] if row else [])
            ax.tick_params(labelsize=11, pad=3)
            if row == 0:
                ax.set_title(NAMES[i], weight="bold", size=13, pad=5)
            for j, k in enumerate(["never", "fixed", "fixed2", "dynamic"]):
                vals = [score(m, p, k, metric) for p in RETENTIONS]
                ax.plot(
                    RETENTIONS,
                    vals,
                    c=palette[j],
                    marker=symbols[j],
                    ms=4.8,
                    lw=1.85,
                    ls=styles[j],
                    mec="white",
                    mew=0.5,
                )
    f.text(0.015, 0.68, "Either\ntry", weight="bold", va="center", size=13)
    f.text(0.015, 0.28, "First\ntry", weight="bold", va="center", size=13)
    f.text(0.56, 0.022, "KV retained", size=12, ha="center", va="bottom")
    save(f, "retention")


def budget_table():
    f = plt.figure(figsize=(9, 3.05))
    ax = f.add_axes([0, 0, 1, 1])
    ax.axis("off")
    lines = []
    for method, label, p in [("agentkv", "AgentKV", 50), ("streamingllm", "StreamingLLM", 90)]:
        a = score(method, p, "fixed2")
        b = score(method, p, "fixed2", seconds=1800)
        lines.append([label, str(p) + "%", f"{a} / 150", f"{b} / 150", f"{b - a:+d}"])
    t = ax.table(
        cellText=lines,
        colLabels=["Fixed @ 2", "KV retained", "120 s", "1,800 s", "Gain"],
        colWidths=[0.285, 0.20, 0.18, 0.19, 0.145],
        bbox=[0, 0.06, 1, 0.90],
        cellLoc="center",
    )
    t.auto_set_font_size(False)
    for (i, j), cell in t.get_celld().items():
        col = [BLACK, COLORS[2], COLORS[0]][i]
        cell.PAD = 0.075
        cell.set_edgecolor("white")
        cell.set_facecolor(["#FFFFFF", "#F5ECFE", "#FFF3E8"][i])
        cell.set_text_props(
            fontsize=14 if not i else 16,
            weight="bold" if not i or j in (0, 4) else "normal",
            color=col if j in (0, 4) else BLACK,
            ha="left" if j == 0 else "center",
        )
    for y, wide in [(0.96, 1.4), (0.66, 1), (0.06, 1.4)]:
        ax.axhline(y, 0, 1, c=BLACK, lw=wide)
    save(f, "budget")


if __name__ == "__main__":
    with mpl.rc_context(STYLE):
        headline()
        fixed_trigger_comparison()
        retention_curves()
        budget_table()
