# Judges vs blind human labels (version A)

n = 10 rows, sampled from results/A.csv with seed 1 (2 per noise condition). The human labeled them blind: no scores, metrics or conditions were visible.
Positive class = **meaning preserved** (human_kept = 1). Human: 3 preserved, 7 changed.

## Confusion matrices

### LLM judge (meaning_preserved)

| | human: preserved | human: changed |
|---|---|---|
| **predicted preserved** | 3 (TP) | 6 (FP) |
| **predicted changed** | 0 (FN) | 1 (TN) |

accuracy 0.40 · precision 0.33 · recall 1.00 · F1 0.50 · Cohen's kappa 0.09

### Cosine ≥ 0.85

| | human: preserved | human: changed |
|---|---|---|
| **predicted preserved** | 3 (TP) | 7 (FP) |
| **predicted changed** | 0 (FN) | 0 (TN) |

accuracy 0.30 · precision 0.30 · recall 1.00 · F1 0.46 · Cohen's kappa 0.00

## Per row

| id | text | condition | human | judge | judge score | cosine | cos≥0.85 |
|---|---|---|---|---|---|---|---|
| h01 | t1 | char0.4 | 0 | 1 ✗ | 4 | 0.986 | 1 ✗ |
| h02 | t1 | word0.4 | 0 | 1 ✗ | 2 | 0.960 | 1 ✗ |
| h03 | t1 | char0.2 | 1 | 1 | 5 | 0.978 | 1 |
| h04 | t4 | word0.4 | 0 | 1 ✗ | 3 | 0.875 | 1 ✗ |
| h05 | t2 | char0.4 | 0 | 1 ✗ | 4 | 0.971 | 1 ✗ |
| h06 | t2 | char0.2 | 1 | 1 | 5 | 0.983 | 1 |
| h07 | t4 | word0.2 | 0 | 0 | 2 | 0.875 | 1 ✗ |
| h08 | t2 | none | 0 | 1 ✗ | 5 | 0.976 | 1 ✗ |
| h09 | t2 | word0.2 | 0 | 1 ✗ | 3 | 0.925 | 1 ✗ |
| h10 | t3 | none | 1 | 1 | 4 | 0.919 | 1 |

✗ = disagrees with the human label.
