# A different model for each debater

Run on 2026-12-22. 24 questions, judged blind by `claude-opus-5-5` in both orders.

Debaters: reasoning on the default model, risk on `anthropic:claude-opus-5-5`, critic on
`deepseek:deepseek-flash`. The options, the findings and the synthesizer are the same as in the
one-model debate, so only the debate and the vote differ.

| | One model | Mixed models |
| --- | --- | --- |
| Debates where everyone agreed in round 1 | 21 of 24 | 19 of 24 |
| Times a debater changed position | 0 | 4 |

- The mixed debate chose a different option from the one-model debate in 1 of 24 questions.
- 1 of 24 mixed debates ended too close to call.
- Mean tokens for the debate, vote and write-up: 93,533.

| Mixed debate compared with | Wins | Loses | Tie | p-value |
| --- | --- | --- | --- | --- |
| The one-model debate | 4 | 5 | 15 | 1.0 |
| One agent with the same findings | 9 | 5 | 10 | 0.424 |
| One agent with one web search | 21 | 2 | 1 | 0.0001 |

Limits: one run per question, one judge model, no ground truth. The three models differ in
strength as well as in kind, so this cannot separate "different" from "stronger".
