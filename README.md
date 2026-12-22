# MADE — Multi-Agent Decision Engine

Ask a hard question, such as "Should we raise our price from $12 to $18?". AI agents research it, argue about it and vote. You get a written recommendation, and you can read every argument behind it. Risky or uncertain decisions wait for a person to approve them.

## How a decision is made

```
Your question
  -> Plan: 2 to 4 options and a list of tasks
  -> Agents work on the tasks, in parallel where they can
  -> Debate: 2 rounds
  -> Vote (one extra round if it is too close)
  -> Written decision
  -> Human review, only if needed
  -> Saved in Postgres
```

| Agent | Job |
| --- | --- |
| Research | Searches the web (Tavily) and reports facts with sources |
| Reasoning | Compares the options on their merits |
| Risk | Finds what could go wrong and scores the risk from 0 to 10 |
| Critic | Looks for gaps and weak assumptions |
| Synthesizer | Writes the final decision after the vote |

### The debate

- **Round 1.** Reasoning, Risk and Critic each pick an option, without seeing each other's answer.
- **Round 2.** Each agent must accept the strongest point against it before it replies. The reply format enforces this: an answer without one is rejected.
- **When everyone agrees.** There is nothing to rebut, so the Critic is assigned to argue the best alternative and the others must answer it. This is shown as an assigned argument. It does not change the Critic's own vote.
- **Skipping it.** A decision can be submitted without the debate (`"debate": false`, or the checkbox in the app). One agent then chooses from the findings. The measurements below are why this exists.
- **Vote.** Each agent ranks every option. Points are multiplied by the agent's confidence. The winner must lead by 15%, or there is one tiebreak round.

### When a person has to approve

- the risk score is 8 or higher, or the risk analysis failed
- confidence is below 60%
- the vote is still too close after the tiebreak
- you asked to approve it yourself

If you reject a decision, the agents plan again using your notes, once.

## Does the debate help? Measured

24 decision questions, answered three ways by Claude Sonnet 5.5 and judged blind by Claude Opus 5.5. Each pair was judged twice with the positions swapped, and a win counts only if it holds both times.

| Full pipeline compared with | Pipeline wins | Pipeline loses | Tie |
| --- | --- | --- | --- |
| One agent with one web search | 21 | 3 | 0 |
| One agent given the pipeline's own findings, with no debate | 2 | 13 | 9 |

What this says:

- **The research and analysis stage is worth it.** The pipeline beat a lone agent on 21 of 24 questions.
- **The debate and vote are not, yet.** One agent that read the same findings and wrote the answer directly did as well or better on 22 of 24 questions, for about 8% of the tokens.
- **The debaters rarely disagree.** They all picked the same option in round 1 in 21 of 24 debates, and no debater changed position in any of them. The single agent picked the same option as the debate in 21 of 24.
- **Much of that loss was the final write-up.** The judge marked the pipeline down for mentioning things the reader never saw, such as "the critic" or "option 1". After the synthesizer was told to write for a reader who has not seen the debate, the same 24 saved runs were written up and judged again: 6 wins, 6 losses, 12 ties against the single agent with the same findings, and 22 wins, 1 loss, 1 tie against the lone agent.

So after the fix the debate matches a single well-informed agent and does not beat it. Two cautions: the fix was tuned and tested on the same 24 questions, and the new write-ups are about 14% longer, which may account for part of the gain.

### A different model for each debater

The debate was run again on the same findings with three different models: reasoning on Claude Sonnet 5.5, risk on Claude Opus 5.5 and critic on DeepSeek.

| | One model | Three models |
| --- | --- | --- |
| Debates where everyone agreed in round 1 | 21 of 24 | 19 of 24 |
| Times a debater changed position | 0 | 4 |
| Result against the one-model debate | | 4 wins, 5 losses, 15 ties |
| Result against one agent with the same findings | 6 wins, 6 losses, 12 ties | 9 wins, 5 losses, 10 ties |

Different models disagree slightly more, but the final option changed in only 1 of 24 questions and the answers were not measurably better. The 9 to 5 result is within what chance would produce (p = 0.42).

### Each debater with its own evidence

Next, each debater ran one web search from its own angle before the debate: evidence and results (reasoning), failures and risks (risk), criticism (critic). Only that debater saw what it found, so the others heard it only if it was argued. For a fair test, a single agent was given all the same evidence, including the three extra searches, with no debate.

| Comparison | First wins | Second wins | Tie |
| --- | --- | --- | --- |
| Private-evidence debate against one agent with all the same evidence | 11 | 4 | 9 |
| Private-evidence debate against the plain debate | 11 | 8 | 5 |
| Plain debate against one agent with the original findings | 7 | 6 | 11 |

This is the first version of the debate that came out ahead of a single agent holding the same evidence. It is not proof: 11 to 4 over 24 questions could still be chance (p = 0.12). Debaters changed position 4 times, against 0 in the plain debate, and the chosen option differed in 2 of 24 questions. It uses about 17% more tokens than the plain debate. It is off by default; turn it on with `DEBATE_PRIVATE_RESEARCH=true`.

Telling the debaters the background made no measurable difference (7 wins, 9 losses, 8 ties against the earlier debate without it).

### What it adds up to

On these 24 questions, the value of the pipeline comes from its research and analysis. A debate over shared findings uses most of the tokens and does not improve the answer, with one model or with three. A debate where each side brings its own evidence looks better, but 24 questions are too few to be sure. Either way the debate gives a readable record of the case against the decision.

The debate is therefore optional. One real decision without it used 55,319 tokens, against 137,005 and 153,298 for the same question with the debate. It was not faster (112 seconds), because the research takes most of the time. That is a single run.

The measurements above were taken before the debaters were given the background you type; they now get it directly. The effect of that change has not been measured.

### Cost

| | Full pipeline | One agent, one search | One agent, same findings |
| --- | --- | --- | --- |
| Mean tokens | 128,385 | 4,350 | 9,764, plus the research |
| Mean seconds | 113 | 11 | 9, plus the research |

Limits: one run per question, one judge model, no ground truth, and 10 analysis tasks failed across the 24 original runs. The cause was found afterwards: the reply format asked each agent for its "reasoning steps", which a safety filter on current Claude models declines. The field was renamed and a re-run of 40 tasks had no failures. The saved findings used above predate that fix. Full numbers are in [RESULTS.md](backend/evals/RESULTS.md), [RESULTS-rewrite.md](backend/evals/RESULTS-rewrite.md), [RESULTS-mixed.md](backend/evals/RESULTS-mixed.md) and [RESULTS-private.md](backend/evals/RESULTS-private.md) under `backend/evals/`, and every answer and verdict is in `backend/evals/results/`.

Run it yourself (about $0.50 a question):

```bash
cd backend && .venv/bin/python -m evals.run --limit 2
cd backend && .venv/bin/python -m evals.rejudge     # after changing the synthesizer
cd backend && .venv/bin/python -m evals.mixed       # a different model for each debater
cd backend && .venv/bin/python -m evals.private     # each debater with its own web search
```

## Tech stack

| Part | Choice |
| --- | --- |
| Workflow | LangGraph, with checkpoints in Postgres |
| Model | Claude Sonnet 5.5 by default; DeepSeek also supported (`LLM_PROVIDER`) |
| Web search | Tavily |
| API | FastAPI, with a WebSocket for live progress |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Frontend | Next.js 15, React 19 |

Because progress is checkpointed, a decision that is interrupted by a server restart continues from its last finished step.

## Run it

Needs Docker, Python 3.12 or newer, [uv](https://docs.astral.sh/uv/) and Node.

```bash
cp .env.example .env          # then add your keys
docker compose up -d postgres

cd backend
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload     # http://localhost:8000/docs

# second terminal
cd frontend
npm install
npm run dev                                 # http://localhost:3000
```

Tests use scripted model replies, so they need no keys and cost nothing:

```bash
cd backend && .venv/bin/python -m pytest
```

## API

| Request | Purpose |
| --- | --- |
| `POST /api/v1/decisions/` | Submit a question |
| `GET /api/v1/decisions/` | List past decisions |
| `GET /api/v1/decisions/{id}` | Read one decision in full |
| `POST /api/v1/decisions/{id}/review` | Approve or reject |
| `POST /api/v1/decisions/{id}/outcome` | Record what happened in real life |
| `WS /api/v1/ws/{id}` | Watch it live |

## Project structure

```
backend/app/
  llm.py            Model wrapper: validated JSON out, one retry
  agents/           The five agents
  consensus/        Debate, voting, tiebreak
  orchestration/    Planning, the LangGraph graph, the orchestrator
  platform/         Storage and review notifications
  communication/    Live progress events
  api/v1/           Endpoints
backend/evals/      The comparison of the pipeline against a single agent
frontend/src/       Pages and the debate view
```

## Not built yet

- Proof that the debate improves answers. The private-evidence debate is the best candidate and needs more questions to confirm
- Memory of past decisions
- Login and rate limiting (the API is open; run it locally only)
- Monitoring
- A time limit on human reviews

## License

MIT
