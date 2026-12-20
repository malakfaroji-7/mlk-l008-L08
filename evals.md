# Lesson 8 eval: EN → FR → HE → EN translation loop

**Setup.** Three translator agents run on Haiku (`.claude/agents/translator-*.md`; prompts in [versions/A](versions/A) and [versions/B](versions/B)). The judge runs on Sonnet with Bash and Read only ([versions/judge.md](versions/judge.md)). It sees only the original and the final text, runs [judge_tools.py](judge_tools.py) (Levenshtein plus multilingual MiniLM cosine) and returns JSON with a score from 1 to 5. Test set: [texts/t1–t4](texts) (an academic abstract, a news story, an idiom-heavy text, a text with names, numbers and dates). Noise from [noise.py](noise.py): none, char 20/40 %, word 20/40 %, seed 42. That makes 20 loops per version, run by [run_loop.py](run_loop.py). Every call is a fresh `claude -p` session on the subscription, with no API key. All outputs are logged ([log-A](runs/log-A.jsonl), [log-B](runs/log-B.jsonl)). A first in-session loop is in [runs/t1-loop.md](runs/t1-loop.md).

**Results** (mean judge score / cosine / Levenshtein; data in [A.csv](results/A.csv) and [B.csv](results/B.csv), plot in [noise-A.png](results/noise-A.png))

| | none | char 0.2 | char 0.4 | word 0.2 | word 0.4 |
|---|---|---|---|---|---|
| A | 4.50 / .954 / .779 | 3.75 / .947 / .755 | 3.25 / .950 / .761 | 3.00 / .851 / .713 | 2.75 / .849 / .675 |
| B | 3.75 / .902 / .741 | 3.50 / .885 / .717 | 3.00 / .915 / .742 | 2.25 / .780 / .522 | 2.50 / .863 / .547 |

- **Word noise hurts more than character noise.** The translators repair typos, so cosine stays flat under character noise. Missing or swapped words can't be repaired, and in one case the noise removed a "not", which flipped a fact (t4, word 0.2).
- **Judges vs blind human labels** ([confusion.md](results/confusion.md), [png](results/confusion.png); [human.csv](results/human.csv), n = 10): the judge's `meaning_preserved` agreed with the human on 4/10 rows (κ 0.09) and cosine ≥ 0.85 on 3/10 (κ 0.00). Both said "preserved" too often (6 and 7 false positives, no false negatives).
- **A/B test** ([ab.md](results/ab.md)): H0, "B is not better than A", is not rejected (judge p = 0.996, cosine p = 0.955; paired permutation test, 10,000 flips). B averaged lower: judge 3.00 vs 3.45, worse on 7 pairs and better on 1. A post-hoc test in the opposite direction gives p = 0.026, a lead to follow up, not proof. One cause the logs show: B's French→Hebrew step wrote Urdu, Persian or another non-Hebrew script in 6 of 20 loops (A: 2 of 20). Twice it translated only the first sentence, and at least twice it wrote meta text ("No, the run is happening now…") into the translation.

**When each metric is wrong**
- *Levenshtein*: it penalizes any paraphrase (only 0.78 even with no noise) and barely notices a one-letter name change (Moreli → Morli still scores 0.87).
- *Cosine*: it misses factual errors. A text with wrong names and an invented reason scored 0.97, and ≥ 0.85 passed all 10 human-checked rows.
- *Judge*: its `meaning_preserved` flag is lenient (true even with score 2). A cut-off at score ≥ 4 matches the human on 7/10 rows. It is also a single run, and it sees the metric values before scoring.
- *Human*: one labeler, 10 rows, read through an Arabic translation made by Claude.

**Audit: product vs evaluation** (tokens including cache; cost = API-price equivalent reported by the CLI, not billed)

| Calls | Tokens | Cost |
|---|---|---|
| Product: A translators (60) | 83,027 | $0.025 |
| Eval: A judge (20) + B translators (60) + B judge (20) + 1 rerun + step 7 test | 508,647 | $0.446 |
| **Total** | **591,674** | **$0.471** |

The product calls were **14 % of tokens and 5 % of cost**. Evaluation was 86 % / 95 %, close to the lesson's 10/90 rule. Not counted: 3 failed calls (a Haiku refusal, a timeout, an unknown error), the step 4 subagents (about 13.5k tokens) and this chat session. Two B calls have inflated seconds (955 s and 1,886 s) because the Mac slept during them.

**Limitations.** Only 4 texts, 1 seed and 1 repeat per condition. 10 human labels from one person. The output language of each step was not checked, so some loops were not really EN→FR→HE→EN. The B prompts also include "never print the list", the fix the lesson suggests for leaked lists.

**Next steps (homework).** (1) Add a language check with retry to `run_loop.py`. (2) Add texts t5–t6, including a Hebrew source text. (3) Use noise 0–0.5 and seeds 42–44, and plot mean ± sd. (4) Sweep the cosine threshold from 0.60 to 0.95 (`threshold.png`). (5) Collect at least 40 labels from two labelers. (6) Run a second A/B test with one change, e.g. B without the "silently list" task, or a Haiku judge vs the Sonnet judge. (7) Tie the judge's `meaning_preserved` to its score.
