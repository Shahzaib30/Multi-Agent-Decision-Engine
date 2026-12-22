# A debate where each debater brings its own evidence

Run on 2026-12-22. 24 questions, judged blind by `claude-opus-5-5` in both orders.

Before the debate, each debater ran one web search from its own angle: evidence and results
(reasoning), failures and risks (risk), criticism (critic). Only that debater saw the results.
The options and findings are the saved ones from the first run. Both debates here were told the
background, which earlier debates were not.

| | Plain debate | Debate with private evidence |
| --- | --- | --- |
| Everyone agreed in round 1 | 19 of 24 | 18 of 24 |
| Times a debater changed position | 0 | 4 |
| Too close to call | 1 | 1 |
| Mean tokens (debate, vote, write-up) | 107,959 | 126,077 |
| Mean seconds | 31 | 37 |

- The two debates chose a different option in 2 of 24 questions.
- 72 of 72 private searches returned results.
- One agent given all the same evidence chose the same option as the private debate in 19 of 24.

| Comparison | First wins | Second wins | Tie | p-value |
| --- | --- | --- | --- | --- |
| Private debate against plain debate | 11 | 8 | 5 | 0.6476 |
| Private debate against one agent with all the same evidence | 11 | 4 | 9 | 0.1185 |
| Private debate against one agent with the original findings | 11 | 6 | 7 | 0.3323 |
| Plain debate against one agent with the original findings | 7 | 6 | 11 | 1.0 |
| Plain debate with background against the earlier one without | 7 | 9 | 8 | 0.8036 |

The second row is the fair test of the debate itself, because both sides have the same evidence.
A p-value above 0.05 means the difference could be chance.

Limits: one run per question, one judge model, no ground truth. The saved findings come from
runs in which some analysis tasks were declined by a safety filter, a fault fixed since.
