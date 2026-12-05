"""Top-1 comprehension accuracy by ending, from by_form.csv.

    uv run --with matplotlib python baseline/charts.py
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(OUT / "by_form.csv", encoding="utf-8")))
BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#191919", "#666666"
series = [("SplitRandom", "random split", BLUE), ("SplitCell", "cell split (unseen ending combinations)", ORANGE)]
panels = [("case", "Case", ["nom", "gen", "acc", "dat", "loc", "abl", "ins"]),
          ("number", "Number", ["sg", "pl"]),
          ("possession", "Possessive", ["none", "1sg", "2sg", "2sg.formal", "3", "1pl"]),
          ("morphs", "Morphs in the form", ["1", "2", "3", "4"])]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#cccccc"})
fig, axes = plt.subplots(1, 4, figsize=(14, 3.6), gridspec_kw={"width_ratios": [7, 2, 6, 4]})
for ax, (key, title, order) in zip(axes, panels):
    w = 0.38
    for k, (split, label, col) in enumerate(series):
        hit, n = defaultdict(int), defaultdict(int)
        for r in rows:
            if r["split"] == split and r["model"] == "fasttext_equal":
                n[r[key]] += 1
                hit[r[key]] += r["comprehension_rank"] == "1"
        xs = [i + (k - 0.5) * w for i in range(len(order))]
        ys = [100 * hit[v] / n[v] if n[v] else 0 for v in order]
        ax.bar(xs, ys, w - 0.04, color=col, label=label if ax is axes[0] else None)
        for x, y, v in zip(xs, ys, order):
            if n[v] >= 15:
                ax.text(x, y + 1.5, f"{y:.0f}", ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(range(len(order)), order)
    ax.set_ylim(0, 105)
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors=GREY, length=0)
    ax.grid(axis="y", color="#eeeeee", lw=0.8)
    ax.set_axisbelow(True)
axes[0].set_ylabel("test forms recognised, % (top 1 of 9,996)", color=GREY)
axes[0].legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.32), ncol=2, fontsize=8)
fig.text(0.01, 0.01, "Comprehension, fastText meanings, equal weights. Bars with fewer than 15 test forms carry no number.", fontsize=7, color=GREY)
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig(OUT / "by_ending.png", dpi=160)
