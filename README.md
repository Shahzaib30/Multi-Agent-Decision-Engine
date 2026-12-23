# MADE — Multi-Agent Decision Engine

Ask a hard question, such as "Should we raise our price from $12 to $18?". AI agents research it on the web, weigh the options and write a recommendation. Every fact in it carries a numbered link to its source, and each source is rated for how far it can be trusted. Risky or uncertain decisions wait for a person to approve them.

Tell it later how the decision turned out, and it uses that the next time a similar question comes up.

![A finished decision with numbered citations](docs/images/decision.png)

I also measured whether making the agents debate improves the answer. On 48 questions it did not. The numbers are [below](#does-the-debate-help-measured), and the debate is now optional.

## How a decision is made

```
Your question
  -> Memory: lessons from similar past decisions whose outcome is known
  -> Plan: 2 to 4 options and a list of tasks
  -> Agents work on the tasks, in parallel where they can
  -> Debate and vote (optional)
  -> Written decision, with citations
  -> Human review, only if needed
  -> Saved in Postgres
```

| Agent | Job |
| --- | --- |
| Research | Writes its own search queries, reads the results and reports facts with numbered, rated sources |
| Reasoning | Compares the options on their merits |
| Risk | Finds what could go wrong and scores the risk from 0 to 10 |
| Critic | Looks for gaps and weak assumptions |
| Synthesizer | Writes the final decision after the vote |

### Sources you can check

- **Several searches per task.** The research agent writes two or three queries for each task, covering different angles, and merges the results.
- **Every source is rated.** High means primary data, official statistics or peer-reviewed work. Medium means established news and independent analysis. Low means vendor marketing, forums and undated pages.
- **Facts carry their source.** Text cites sources as numbers, and the numbers stay attached as the fact passes from agent to agent. One list covers the whole decision.
- **No dead citations.** A number that does not match a real source is removed before the decision is saved.
- **Weak evidence is said out loud.** The final text is told to prefer strong sources and to say when a key fact rests on a weak one.

### Memory

After a decision you can record what happened in real life. When a new question comes in, the app looks for past questions that share its topic words, then one model call keeps only those whose outcome teaches something for the new question and writes the lesson. The lessons go to the planner, the agents and the final text, and the decision page shows them with a link to the decision they came from.

Only decisions with a recorded outcome are used, so the memory starts empty and grows with use. Matching is by shared words, not meaning, so a similar question phrased very differently can be missed.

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
- the research found no web sources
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

On those 24 questions the lead was 11 to 4, which could be chance (p = 0.12). So it was tested again on 24 fresh questions with new research, with that comparison fixed in advance, plus one control.

| On 24 fresh questions | Debate wins | Agent wins | Tie |
| --- | --- | --- | --- |
| Private-evidence debate against one agent with all the same evidence | 11 | 4 | 9 |
| The same, with the agent given the debate's own writing instructions (control) | 6 | 5 | 13 |
| Plain debate against that control agent | 7 | 6 | 11 |
| Private-evidence debate against plain debate | 3 | 5 | 16 |

The 11 to 4 lead repeated exactly, and then the control explained it. The debate's final write-up follows fuller writing instructions than the single agent had been given. Once the single agent got the same instructions, the result was even. The lead came from how the answer was written, not from debating.

The private-evidence debate stays in the code as an option (`DEBATE_PRIVATE_RESEARCH=true`, off by default). Debaters changed position 6 times in it against 3 in the plain debate, and it uses about 20% more tokens.

Telling the debaters the background made no measurable difference (7 wins, 9 losses, 8 ties against the earlier debate without it).

### What it adds up to

Across 48 questions and five experiments:

- **Research and analysis are what make the answers good.** The pipeline beat a lone agent with one search about 21 times out of 24.
- **How the final answer is written matters.** Clear writing instructions moved the judged result more than any change to the debate.
- **Debating did not improve the answer** in any form tried: one model, three models, or each debater with its own evidence. A single agent with the same evidence and the same writing instructions does as well for a fraction of the tokens.
- **What the debate gives** is a readable record of the case against the decision, which is why it is kept as an option and not as a fixed cost.

Memory and the numbered sources were built after these experiments, in response to them: the effort went into research, because that is where the quality came from. They have not been measured the same way yet. In one real run the final text carried 7 citations to 8 rated sources, 6 of which the research agent itself rated weak, and the text said so.

One real decision without the debate used 55,319 tokens, against 137,005 and 153,298 for the same question with it. It was not faster (112 seconds), because the research takes most of the time. That is a single run.

### Cost

| | Full pipeline | One agent, one search | One agent, same findings |
| --- | --- | --- | --- |
| Mean tokens | 128,385 | 4,350 | 9,764, plus the research |
| Mean seconds | 113 | 11 | 9, plus the research |

Limits: one run per question, one judge model, no ground truth, and 10 analysis tasks failed across the 24 original runs. The cause was found afterwards: the reply format asked each agent for its "reasoning steps", which a safety filter on current Claude models declines. The field was renamed and a re-run of 40 tasks had no failures. The saved findings used above predate that fix. Full numbers are in [RESULTS.md](backend/evals/RESULTS.md), [RESULTS-rewrite.md](backend/evals/RESULTS-rewrite.md), [RESULTS-mixed.md](backend/evals/RESULTS-mixed.md), [RESULTS-private.md](backend/evals/RESULTS-private.md) and [RESULTS-confirmation.md](backend/evals/RESULTS-confirmation.md) under `backend/evals/`, and every answer and verdict is in `backend/evals/results/` and `backend/evals/results_confirmation/`.

Run it yourself (about $0.50 a question):

```bash
cd backend && .venv/bin/python -m evals.run --limit 2
cd backend && .venv/bin/python -m evals.rejudge     # after changing the synthesizer
cd backend && .venv/bin/python -m evals.mixed       # a different model for each debater
cd backend && .venv/bin/python -m evals.private     # each debater with its own web search
cd backend && .venv/bin/python -m evals.confirm     # the same on 24 fresh questions, with a control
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

Or run everything in Docker. The app is at http://localhost:3000 once the backend reports healthy, which takes about half a minute:

```bash
docker compose up --build postgres backend frontend
```

### Before putting it on a server

Every decision spends model credits, so lock the app first. Set these in `.env`:

| Setting | What it does |
| --- | --- |
| `ACCESS_PASSWORD` | Visitors must sign in with this password. Empty means open to anyone who can reach it |
| `SECRET_KEY` | Signs the session cookie. Use a long random value |
| `DECISIONS_PER_HOUR` | New decisions allowed per client address. Default 20 |
| `APP_ENV=production` | Refuses to start without the two settings above, and sends the cookie over HTTPS only |

Five wrong passwords in a minute lock sign-in for that address until the minute passes. The limits are kept in memory, so they reset on restart and count per server process.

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
| `POST /api/v1/auth/login`, `POST /api/v1/auth/logout` | Sign in and out, when a password is set |
| `GET /api/v1/metrics` | Totals for Prometheus: decisions by status, tokens, cost, reviews waiting |

Each stored decision records the input and output tokens of every model it used, and its cost in US dollars. The prices are in `backend/app/usage.py`. A model that is not in that list gets no cost.

A decision that waits for a review is closed as expired if nobody answers within `HUMAN_GATE_TIMEOUT_SECONDS` (one day by default).

## Project structure

```
backend/app/
  llm.py            Model wrapper: validated JSON out, one retry
  agents/           The five agents
  consensus/        Debate, voting, tiebreak
  orchestration/    Planning, the LangGraph graph, the orchestrator, citations
  platform/         Storage, memory of past decisions, review notifications
  usage.py          Token counts per model, and prices
  communication/    Live progress events
  api/v1/           Endpoints
backend/evals/      The comparison of the pipeline against a single agent
frontend/src/       Pages and the debate view
```

## Not built yet

- A form of debate that improves the answer. Three were measured and none did
- A measurement of what memory and citations add. They work, but their effect on answer quality is not measured
- Memory that matches by meaning. It matches by shared words
- Separate accounts. There is one shared password, so reviews are not tied to a person
- Dashboards and alerts. The metrics endpoint exists; Prometheus and Grafana are in `docker-compose.yml` but not set up

## License

MIT
