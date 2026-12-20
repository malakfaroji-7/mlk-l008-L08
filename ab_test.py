#!/usr/bin/env python3
"""Paired one-sided permutation test: is version B better than version A?

Usage:
    python3 ab_test.py [results/A.csv results/B.csv] [--out results/ab.md]

Rows are paired by (text, noise_type, noise_level), so each text is
compared with itself. H0: B is not better than A. Under H0 the A/B labels
inside a pair are exchangeable, so each paired difference d = B - A is
equally likely to have had the opposite sign. We flip the signs at random
10,000 times (seed 0) and count how often the mean difference is at least
as large as the observed one: one-sided p = (count + 1) / (10,000 + 1).
Effect size = mean(d) / sd(d) (paired Cohen's d, sample sd).
"""
import argparse
import csv
import random
from statistics import mean, stdev

METRICS = [("judge_score", "score"), ("cosine_sim", "cosine_sim")]
N_PERM, SEED, ALPHA = 10_000, 0, 0.05


def load(path):
    with open(path, encoding="utf-8") as fh:
        return {(r["text"], r["noise_type"], r["noise_level"]): r for r in csv.DictReader(fh)}


def perm_test(diffs, n_perm=N_PERM, seed=SEED):
    rng = random.Random(seed)
    obs = mean(diffs)
    hits = 0
    for _ in range(n_perm):
        if mean(d if rng.random() < 0.5 else -d for d in diffs) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (n_perm + 1)


def analyse(a, b, column):
    keys = sorted(set(a) & set(b))
    xa = [float(a[k][column]) for k in keys]
    xb = [float(b[k][column]) for k in keys]
    d = [y - x for x, y in zip(xa, xb)]
    sd = stdev(d) if len(d) > 1 else 0.0
    return {"n": len(d), "mean_a": mean(xa), "mean_b": mean(xb), "diff": mean(d),
            "p": perm_test(d), "effect": mean(d) / sd if sd > 0 else float("nan"),
            "better": sum(x > 0 for x in d), "same": sum(x == 0 for x in d),
            "worse": sum(x < 0 for x in d)}


def verdict(name, r):
    if r["p"] < ALPHA:
        return f"on {name} we reject H0 (p = {r['p']:.3f} < {ALPHA}): B is better than A"
    return (f"on {name} we cannot reject H0 (p = {r['p']:.3f} ≥ {ALPHA}): "
            "no improvement was shown (this does not mean B is worse)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a", nargs="?", default="results/A.csv")
    ap.add_argument("b", nargs="?", default="results/B.csv")
    ap.add_argument("--out", default="results/ab.md")
    args = ap.parse_args()
    a, b = load(args.a), load(args.b)
    missing = set(a) ^ set(b)
    res = {name: analyse(a, b, col) for name, col in METRICS}
    n = res["judge_score"]["n"]
    lines = ["# A/B test: version B vs version A", "",
             "**H0:** version B is not better than version A.  ",
             "**H1 (one-sided):** version B scores higher than version A.", "",
             f"Pairs: {n} (texts × noise conditions, same seed 42). "
             f"Paired permutation test, {N_PERM:,} random sign flips, seed {SEED}. "
             "Effect size = mean difference / sd of the differences.", "",
             "| metric | mean A | mean B | diff (B−A) | B>A / = / B<A | one-sided p | effect size |",
             "|---|---|---|---|---|---|---|"]
    for name, r in res.items():
        lines.append(f"| {name} | {r['mean_a']:.3f} | {r['mean_b']:.3f} | {r['diff']:+.3f} | "
                     f"{r['better']} / {r['same']} / {r['worse']} | {r['p']:.4f} | "
                     f"{r['effect']:.2f} |")
    if missing:
        lines += ["", f"⚠ {len(missing)} conditions present in only one file were left out."]
    lines += ["", "**Conclusion:** " + verdict("the judge score", res["judge_score"]) + "; "
              + verdict("cosine similarity", res["cosine_sim"]) + ".", ""]
    worse = [(name, r) for name, r in res.items() if r["diff"] < 0]
    if worse:  # the data point the other way: say so, clearly labelled as post hoc
        parts = []
        for name, r in worse:
            keys = sorted(set(a) & set(b))
            col = dict(METRICS)[name]
            d = [float(a[k][col]) - float(b[k][col]) for k in keys]  # A - B
            parts.append(f"{name} p = {perm_test(d):.4f}")
        lines += ["**Exploratory note (post hoc, not the planned test):** the observed differences "
                  "favour A. Testing the opposite direction (H0: A is not better than B) gives "
                  + ", ".join(parts) + ". Because this direction was chosen after seeing the data, "
                  "treat it as a lead for a new experiment, not as proof.", ""]
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
