# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Compare automatic judges with blind human labels.

Usage:
    uv run confusion.py

Inputs:  results/human.csv (id, original, final, human_kept)
         runs/human-key.json (id -> text, condition; hidden during labeling)
         results/A.csv (judge verdict and metrics per text x condition)
Outputs: results/confusion.md, results/confusion.png

Positive class = "meaning preserved" (human_kept = 1).
Predictors:
    judge         - the LLM judge's meaning_preserved field
    cosine>=0.85  - embedding cosine similarity at or above 0.85
"""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COSINE_THRESHOLD = 0.85


def load():
    with open("results/human.csv", encoding="utf-8-sig") as fh:
        human = {r["id"]: r for r in csv.DictReader(fh)}
    key = {k["id"]: k for k in json.load(open("runs/human-key.json"))}
    with open("results/A.csv", encoding="utf-8") as fh:
        auto = {(r["text"], r["condition"]): r for r in csv.DictReader(fh)}
    rows = []
    for hid in sorted(human):
        if human[hid]["human_kept"] not in ("0", "1"):
            raise SystemExit(f"{hid} has no human label yet")
        k = key[hid]
        a = auto[(k["text"], k["condition"])]
        rows.append({"id": hid, "text": k["text"], "condition": k["condition"],
                     "human": int(human[hid]["human_kept"]),
                     "judge": int(a["meaning_preserved"] == "True"),
                     "score": int(a["score"]),
                     "cosine_sim": float(a["cosine_sim"]),
                     "cosine": int(float(a["cosine_sim"]) >= COSINE_THRESHOLD),
                     "reason": a["reason"]})
    return rows


def matrix(rows, pred):
    """Return tp, fp, fn, tn with 'preserved' (1) as the positive class."""
    tp = sum(r[pred] == 1 and r["human"] == 1 for r in rows)
    fp = sum(r[pred] == 1 and r["human"] == 0 for r in rows)
    fn = sum(r[pred] == 0 and r["human"] == 1 for r in rows)
    tn = sum(r[pred] == 0 and r["human"] == 0 for r in rows)
    return tp, fp, fn, tn


def stats(tp, fp, fn, tn):
    n = tp + fp + fn + tn
    acc = (tp + tn) / n
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if tp else 0.0
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / n ** 2  # chance agreement
    kappa = (acc - pe) / (1 - pe) if pe < 1 else float("nan")
    return {"accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "kappa": kappa}


def fmt(x):
    return "n/a" if x != x else f"{x:.2f}"


def write_md(rows, results):
    L = ["# Judges vs blind human labels (version A)", "",
         f"n = {len(rows)} rows, sampled from results/A.csv with seed 1 (2 per noise condition). "
         "The human labeled them blind: no scores, metrics or conditions were visible.",
         "Positive class = **meaning preserved** (human_kept = 1). "
         f"Human: {sum(r['human'] for r in rows)} preserved, "
         f"{len(rows) - sum(r['human'] for r in rows)} changed.", "",
         "## Confusion matrices", ""]
    for name, (tp, fp, fn, tn), s in results:
        L += [f"### {name}", "",
              "| | human: preserved | human: changed |", "|---|---|---|",
              f"| **predicted preserved** | {tp} (TP) | {fp} (FP) |",
              f"| **predicted changed** | {fn} (FN) | {tn} (TN) |", "",
              "accuracy {accuracy} · precision {precision} · recall {recall} · "
              "F1 {f1} · Cohen's kappa {kappa}".format(**{k: fmt(v) for k, v in s.items()}), ""]
    L += ["## Per row", "",
          "| id | text | condition | human | judge | judge score | cosine | cos≥0.85 |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = lambda p: f"{r[p]}" + ("" if r[p] == r["human"] else " ✗")
        L.append(f"| {r['id']} | {r['text']} | {r['condition']} | {r['human']} | {mark('judge')} "
                 f"| {r['score']} | {r['cosine_sim']:.3f} | {mark('cosine')} |")
    L += ["", "✗ = disagrees with the human label.", ""]
    with open("results/confusion.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


def plot(results):
    fig, axes = plt.subplots(1, len(results), figsize=(4.6 * len(results), 4.2))
    for ax, (name, (tp, fp, fn, tn), s) in zip(axes, results):
        m = [[tp, fp], [fn, tn]]
        ax.imshow(m, cmap="Blues", vmin=0, vmax=max(max(row) for row in m) or 1)
        for i in range(2):
            for j in range(2):
                tag = [["TP", "FP"], ["FN", "TN"]][i][j]
                ax.text(j, i, f"{m[i][j]}\n{tag}", ha="center", va="center", fontsize=13,
                        color="white" if m[i][j] > 2 else "black")
        ax.set_xticks([0, 1], ["preserved", "changed"])
        ax.set_yticks([0, 1], ["preserved", "changed"])
        ax.set_xlabel("Human label")
        ax.set_ylabel("Predicted")
        ax.set_title(f"{name}\nacc {fmt(s['accuracy'])} · κ {fmt(s['kappa'])}", fontsize=11)
    fig.suptitle("Automatic judges vs blind human labels (n = 10)")
    fig.tight_layout()
    fig.savefig("results/confusion.png", dpi=150)


def main():
    rows = load()
    results = []
    for name, pred in (("LLM judge (meaning_preserved)", "judge"),
                       (f"Cosine ≥ {COSINE_THRESHOLD}", "cosine")):
        cm = matrix(rows, pred)
        results.append((name, cm, stats(*cm)))
    write_md(rows, results)
    plot(results)
    for name, cm, s in results:
        print(name, "TP FP FN TN =", cm, {k: fmt(v) for k, v in s.items()})
    print("saved results/confusion.md and results/confusion.png")


if __name__ == "__main__":
    main()
