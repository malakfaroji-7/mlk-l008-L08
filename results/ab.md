# A/B test: version B vs version A

**H0:** version B is not better than version A.  
**H1 (one-sided):** version B scores higher than version A.

Pairs: 20 (texts × noise conditions, same seed 42). Paired permutation test, 10,000 random sign flips, seed 0. Effect size = mean difference / sd of the differences.

| metric | mean A | mean B | diff (B−A) | B>A / = / B<A | one-sided p | effect size |
|---|---|---|---|---|---|---|
| judge_score | 3.450 | 3.000 | -0.450 | 1 / 12 / 7 | 0.9956 | -0.51 |
| cosine_sim | 0.910 | 0.869 | -0.041 | 8 / 0 / 12 | 0.9554 | -0.40 |

**Conclusion:** on the judge score we cannot reject H0 (p = 0.996 ≥ 0.05): no improvement was shown (this does not mean B is worse); on cosine similarity we cannot reject H0 (p = 0.955 ≥ 0.05): no improvement was shown (this does not mean B is worse).

**Exploratory note (post hoc, not the planned test):** the observed differences favour A. Testing the opposite direction (H0: A is not better than B) gives judge_score p = 0.0264, cosine_sim p = 0.0447. Because this direction was chosen after seeing the data, treat it as a lead for a new experiment, not as proof.
