# Confirmation: the private-evidence debate on fresh questions

Run on 2026-12-22. 24 new questions with new research, judged blind by
`claude-opus-5-5` in both orders. The first set suggested that a debate in which each debater
brings its own evidence beats one agent given all of the same evidence. That comparison was
fixed as the test before this run.

| The private-evidence debate against one agent with all the same evidence | Debate wins | Agent wins | Tie | p-value |
| --- | --- | --- | --- | --- |
| First set (24 questions, where the idea came from) | 11 | 4 | 9 | 0.1185 |
| This set (24 fresh questions) | 11 | 4 | 9 | 0.1185 |
| Both sets together | 22 | 8 | 18 | 0.0161 |

A p-value above 0.05 means the difference could be chance. Read the control below before
drawing a conclusion from this table: it changes what the lead means.

Other comparisons on this set:

| Comparison | First wins | Second wins | Tie | p-value |
| --- | --- | --- | --- | --- |
| Private-evidence debate against plain debate | 3 | 5 | 16 | 0.7266 |
| Private-evidence debate against one agent with the findings only | 10 | 5 | 9 | 0.3018 |
| Plain debate against one agent with the findings only | 10 | 4 | 10 | 0.1796 |

Control. In the rows above the single agent wrote from a shorter brief than the debate's final
write-up. Here it has all the evidence and the same writing instructions as that write-up, so
the debate is the only difference left:

| Comparison | Debate wins | Agent wins | Tie | p-value |
| --- | --- | --- | --- | --- |
| Private-evidence debate against the control agent | 6 | 5 | 13 | 1.0 |
| Plain debate against the control agent | 7 | 6 | 11 | 1.0 |

If the control rows are close to even, the lead in the first table came from the writing
instructions and not from the debate.

| | Plain debate | Private-evidence debate |
| --- | --- | --- |
| Everyone agreed in round 1 | 20 of 24 | 17 of 24 |
| Times a debater changed position | 3 | 6 |
| Mean tokens (debate, vote, write-up) | 112,429 | 136,000 |

- The two debates chose a different option in 3 of 24 questions.
- 0 of 115 analysis tasks failed in the research for this set.

Limits: one run per question, one judge model, no ground truth.
