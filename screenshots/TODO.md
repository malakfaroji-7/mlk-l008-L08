# Screenshots

All screenshots were captured by hand from the real files and outputs, then checked before being added. All of them are shown in the main [README](../README.md#צילומי-מסך-נקודות-בקרה).

| Status | File | Step | What it shows |
|---|---|---|---|
| ✅ | `step04-subagents.png` | 4 | The three separate subagent calls (translator-fr, then he, then en), excerpted from the Claude Code session transcripts |
| ✅ | `step04-t1-loop-1.png` | 4 | `runs/t1-loop.md`, top: original, French, Hebrew, blind and same-session English |
| ✅ | `step04-t1-loop-2.png` | 4 | `runs/t1-loop.md`, bottom: differences table and takeaway |
| ✅ | `step06-judge-tools.png` | 6 | `judge_tools.py` on ORIG vs R3: Levenshtein 0.7595, cosine 0.6845 |
| ✅ | `step09-noise-plot.png` | 9 | `results/noise-A.png`: character and word noise panels |
| ✅ | `step10-confusion.png` | 10 | `results/confusion.png`: LLM judge and cosine ≥ 0.85 vs human labels |
| ✅ | `step10-confusion-table.png` | 10 | `results/confusion.md`: matrices with accuracy, precision, recall, F1 and κ |
| ✅ | `step11-ab-test.png` | 11 | `results/ab.md`: H0, p-values, effect sizes and conclusion |
| optional | `step12-readme.png` | 12 | `README.md` or `evals.md` (not taken) |

Notes:
- The step 4 screenshots show "Edited" in the TextEdit title bar because of an accidental space typed while viewing. The files' content in the screenshots is correct. `runs/t1-loop.md` itself was restored to its committed version.
- `step06-judge-tools.png` was captured from the Claude Code session's display of the real local run. The values are the actual output of `judge_tools.py`.
