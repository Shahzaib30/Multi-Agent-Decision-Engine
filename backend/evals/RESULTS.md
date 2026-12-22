# Debate against a single agent

Run on 2026-12-22. 24 questions. Answers by `claude-sonnet-5-5`, judged blind by `claude-opus-5-5`.

Each pair of answers was judged twice with the positions swapped. A win counts only when the
judge preferred the same answer both times. The p-value is a two-sided sign test on wins and
losses; a value above 0.05 means the difference could be chance.

| Full debate compared with | Debate wins | Debate loses | Tie | p-value |
| --- | --- | --- | --- | --- |
| One agent with one web search | 21 | 3 | 0 | 0.0003 |
| One agent with the debate's own findings | 2 | 13 | 9 | 0.0074 |

- The single agent given the same findings chose the same option as the debate in 21 of 24 questions.
- All debaters agreed in round 1 in 21 of 24 debates.
- Debaters changed position 0 times in total.

| | Full debate | One agent, one search | One agent, same findings |
| --- | --- | --- | --- |
| Mean tokens | 128,385 | 4,350 | 9,764 (plus the research) |
| Mean seconds | 113 | 11 | 9 (plus the research) |

Limits: one run per question, one judge model, and no ground truth. The judge rates the written
recommendation, not what happened after someone followed it.
