# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Plot round-trip quality against noise level, one panel per noise type.

Usage:
    uv run plot.py [results/A.csv] [results/noise-A.png]

The clean condition (none, level 0) is the starting point of both panels.
Lines are means over the texts; faint dots are the individual texts.
"""
import csv
import sys
from collections import defaultdict
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

METRICS = [("cosine_sim", "Cosine similarity", "#2a6fdb", "o"),
           ("levenshtein_sim", "Levenshtein similarity", "#e07b00", "s"),
           ("score_norm", "Judge score / 5", "#1a9e5a", "^")]


def load(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({"text": r["text"], "type": r["noise_type"],
                         "level": float(r["noise_level"]),
                         "cosine_sim": float(r["cosine_sim"]),
                         "levenshtein_sim": float(r["levenshtein_sim"]),
                         "score_norm": float(r["score"]) / 5})
    return rows


def series(rows, kind):
    """Map metric -> {level: [values]}, with the clean runs as level 0."""
    out = {m: defaultdict(list) for m, *_ in METRICS}
    for r in rows:
        if r["type"] in ("none", kind):
            for m, *_ in METRICS:
                out[m][r["level"]].append(r[m])
    return out


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "results/A.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else "results/noise-A.png"
    rows = load(src)
    n_texts = len({r["text"] for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, kind, title in zip(axes, ("char", "word"), ("Character noise", "Word noise")):
        data = series(rows, kind)
        for m, label, color, marker in METRICS:
            levels = sorted(data[m])
            for x in levels:
                ax.scatter([x * 100] * len(data[m][x]), data[m][x], color=color,
                           alpha=0.22, s=18, zorder=2)
            means = [mean(data[m][x]) for x in levels]
            ax.plot([x * 100 for x in levels], means, color=color, marker=marker,
                    lw=2, label=label, zorder=3)
            for x, y in zip(levels, means):
                ax.annotate(f"{y:.2f}", (x * 100, y), textcoords="offset points",
                            xytext=(6, -12 if m == "levenshtein_sim" else 4), fontsize=8, color=color)
        ax.set_title(title)
        ax.set_xlabel("Noise level (%)")
        ax.set_xticks([0, 20, 40])
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("Similarity to clean original (0–1)")
    axes[0].set_ylim(0, 1.05)
    axes[1].legend(loc="lower left", fontsize=9)
    fig.suptitle(f"Round trip EN→FR→HE→EN, version A: mean of {n_texts} texts, seed 42")
    fig.tight_layout()
    fig.savefig(dst, dpi=150)
    print(f"saved {dst}")


if __name__ == "__main__":
    main()
