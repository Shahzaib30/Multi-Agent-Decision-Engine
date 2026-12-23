# Multi-Agent-Decision-Engine

Status on 22 December 2026: the whole app works end to end with the real AI (Claude Sonnet 5.5) and live web search, and has been checked in a browser. The main open question is whether the debate improves the answer.

## 1. What this project is

MADE (Multi-Agent Decision Engine) helps someone make a hard decision. You type a question such as "Should we split our API into services this year?". Several AI agents research it, argue about it and vote. You get a written recommendation and can read every argument behind it.

Most multi-agent projects run agents one after another. Here the agents disagree with each other, can change their minds, and have to settle on one option. If the decision is risky or the agents are unsure, it waits for a person.

It is a portfolio project. The goal is to show real coordination between agents, not just a wrapper around an AI model.

### The agents

| Agent | Job |
| --- | --- |
| Research | Searches the web with Tavily and reports facts with sources |
| Reasoning | Compares the options on their merits |
| Risk | Finds what could go wrong and scores the risk from 0 to 10 |
| Critic | Looks for gaps and weak assumptions |
| Synthesizer | Writes the final decision after the vote |

Reasoning, Risk and Critic take part in the debate and vote.

## 2. How a decision is made

```
Your question
  -> Plan: 2 to 4 options, plus a list of tasks
  -> Agents work on the tasks, in parallel where possible
  -> Debate: 2 rounds
  -> Vote (one extra debate round if it is too close)
  -> Written decision
  -> Human review, only if needed
  -> Final result, saved in Postgres
```

1. **Plan.** The AI lists the options and splits the work into tasks. A plan that cannot run, for example one with circular dependencies, is sent back once to be fixed.
2. **Research and analysis.** Tasks that do not depend on each other run at the same time. If one agent fails, the others carry on.
3. **Debate.** In round 1 each agent picks an option and argues for it. From round 2 each agent must accept the strongest point against it before it answers. It may change sides.
4. **Vote.** Each agent ranks every option. Points are multiplied by how sure the agent is. The winner must lead by at least 15%.
5. **Human review.** The decision pauses if any of these is true:
   - the risk score is 8 or higher, or there is no risk score
   - confidence is below 60%
   - the vote is still too close after the extra round
   - you asked to approve it yourself
6. **Rejection.** If you reject it, the agents plan again using your notes, once. A second rejection ends it.

## 3. How it was planned

**Starting point.** The repo had a good architecture and a finished database schema with 4 tables. Nearly everything else was empty: the agents, the graph, voting and tools were placeholders, and most frontend pages were blank.

**The original plan** had 6 phases, one layer at a time: agents, orchestration, consensus, infrastructure, platform, frontend.

**What changed.** Building layer by layer means nothing runs until the end. The new plan was to get one complete path working first, from question to saved decision, and then widen it.

**Order of work**

1. Fix the problems that would block everything else
2. Voting, task ordering and the AI wrapper
3. Agents, debate and consensus
4. The LangGraph pipeline, storage and API
5. Test on a real Postgres, including a crash
6. Frontend

Tests were written before the code in steps 2 to 4.

**Problems found in the first review**

| Problem | Fix |
| --- | --- |
| Agent results used a reducer meant for chat messages | Removed; a new plan now replaces old results |
| No checkpoints, so no crash recovery | Checkpoints are saved in Postgres |
| Nothing ever set the risk score | Every plan now includes a risk task |
| A rejected decision could loop forever | Limited to one new attempt |
| The Postgres driver for migrations was missing from the dependencies | One driver, psycopg 3, is used everywhere |
| Chroma and the API were set to the same port in `.env.example` | Chroma moved to 8001 |

## 4. How it is designed

### Technology

| Part | Choice | Why |
| --- | --- | --- |
| Workflow | LangGraph | Saves progress at each step and can pause for a person |
| AI model | Claude Sonnet 5.5 | Chosen by the owner; DeepSeek also works and the provider is a setting |
| Web search | Tavily | Simple search API made for AI apps |
| API | FastAPI with WebSocket | Handles background work and live updates |
| Database | PostgreSQL | Stores decisions and LangGraph checkpoints |
| Frontend | Next.js and React | Shows the debate live |

### Main design decisions

- **All AI calls go through one wrapper.** It asks for JSON, checks it, and retries once with the error if it is wrong. Tests can swap in a fake AI.
- **The debate rule is enforced by the code.** A reply that does not accept an opposing point is invalid, so the agent has to answer again.
- **The graph does not touch the database.** The orchestrator runs the graph, saves results and sends live updates. This keeps the graph easy to test.
- **Live updates stay inside one server process.** Redis would only be needed with several servers.
- **Only one answer counts per review.** If two people respond, the second gets an error.

### Database tables

| Table | Holds |
| --- | --- |
| decisions | The question, status, debate, vote, final decision and real outcome |
| agent_results | What each agent found, with sources |
| task_executions | The tasks in the plan and how they ended |
| human_gate_reviews | Why a review was needed and what the reviewer answered |

### API

| Request | Purpose |
| --- | --- |
| `POST /api/v1/decisions/` | Submit a question |
| `GET /api/v1/decisions/` | List past decisions |
| `GET /api/v1/decisions/{id}` | Read one decision in full |
| `POST /api/v1/decisions/{id}/review` | Approve or reject |
| `POST /api/v1/decisions/{id}/outcome` | Record what happened in real life |
| `WS /api/v1/ws/{id}` | Watch it live |

### Frontend

- **Home page:** ask a question and see past decisions.
- **Decision page:** the debate is a grid with one column per option and one row per round. Agents appear under the option they support, so you can see when one changes sides. The review form, findings and outcome are on the same page.

### Where things are

```
backend/app/
  llm.py            AI wrapper
  agents/           The five agents
  consensus/        Debate, voting, tiebreak
  orchestration/    Planning, LangGraph graph, orchestrator
  platform/         Database storage, review notifications
  communication/    Live updates
  api/v1/           Endpoints
frontend/src/       Pages and the debate view
MADE/               Obsidian notes (describe the old design)
```

## 5. Progress

### Done

- [x] Database schema and migrations
- [x] All five agents
- [x] Task planning and parallel execution
- [x] Debate, voting and tiebreak round
- [x] Challenge round: when all agents agree, the Critic must argue the best alternative
- [x] Human review with one retry
- [x] Saving, listing and reading decisions
- [x] Live updates over WebSocket
- [x] Crash recovery, tested by killing the server during a debate
- [x] Runs on Claude Sonnet 5.5 with live Tavily search
- [x] Frontend checked in Chrome from start to finish, on desktop and phone width
- [x] 76 automated tests passing, linter clean
- [x] README and docs rewritten to match what exists

### What real runs showed (22 December 2026)

Five questions were run before and after the challenge round was added, ten real runs in total.

| | Before | After |
| --- | --- | --- |
| Runs where all agents agreed in round 1 | 4 of 5 | 5 of 5 |
| Agents that changed position during a debate | 0 | 0 |
| Tokens per decision | 128K to 192K | 125K to 179K |
| Time per decision | 89 to 209 s | 87 to 290 s |

The challenge round works as built: the Critic made a specific case for another option each time, and the other agents answered it specifically. It did not change any vote. The debate currently documents a decision more than it changes one.

One real bug was found and fixed: an analysis task spent its whole output limit on thinking and returned nothing. The limit was raised from 8,192 to 16,000 and that failure now reports its real cause.

### Debate against a single agent (22 December 2026)

24 questions, answers by Claude Sonnet 5.5, judged blind by Claude Opus 5.5 in both orders.

| Full pipeline compared with | Wins | Loses | Tie |
| --- | --- | --- | --- |
| One agent with one web search | 21 | 3 | 0 |
| One agent given the same findings, no debate | 2 | 13 | 9 |

The research stage clearly helps. The debate and vote do not add anything measurable yet: the debaters agreed from round 1 in 21 of 24 debates and never changed position. Much of the loss was the final write-up, which referred to the debate the reader never saw.

After the synthesizer was changed to write for a reader who has not seen the debate, the same saved runs were judged again: 6 wins, 6 losses and 12 ties against the single agent with the same findings. The debate now matches a single well-informed agent and does not beat it. The new write-ups are about 14% longer, which may explain part of the gain.

### A different model for each debater (22 December 2026)

The debate was run again on the same findings with reasoning on Claude Sonnet 5.5, risk on Claude Opus 5.5 and critic on DeepSeek. Agreement in round 1 fell from 21 to 19 of 24 debates, and debaters changed position 4 times instead of 0. The final option changed in 1 of 24 questions. Against the one-model debate the result was 4 wins, 5 losses and 15 ties, so the answers were not better.

Conclusion so far: the research and analysis stage is what makes the pipeline better than one agent. The debate and vote use most of the tokens and do not improve the answer. They do give a readable record of the case against a decision.

### The debate is now optional (22 December 2026)

A decision can skip the debate and vote. One agent then chooses from the findings. One real run without the debate used 55,319 tokens, against about 137,000 to 153,000 for the same question with it. It took the same time, because the research is the slow part. The debaters and the synthesizer now also receive the background the user types, which they did not before.

### Phase 5: improving the debate (22 December 2026)

**Failed analysis tasks: fixed.** About one analysis task in eight was being declined by a safety filter on the model. The cause was the reply format, which asked each agent for its "reasoning steps". After renaming the field to "key points", 40 of 40 tasks succeeded.

**Each debater with its own evidence.** Each debater now can run one web search from its own angle before the debate, and only it sees the results. On 24 questions this debate beat a single agent holding all the same evidence 11 times, lost 4 and tied 9. That margin could be chance (p = 0.12), so it was tested again.

**Confirmation on 24 fresh questions.** The 11 to 4 lead repeated exactly. A control then explained it: when the single agent was given the same writing instructions as the debate's final write-up, the result was even (6 wins, 5 losses, 13 ties). The lead came from how the answer was written, not from debating. The private-evidence debate also did not beat the plain debate (3 wins, 5 losses, 16 ties). It stays in the code as an option, off by default. All 115 analysis tasks in this run succeeded.

**Conclusion of phase 5.** Research and analysis make the answers good. Clear writing instructions matter. Debating did not improve the answer in any of the three forms tried. The debate is kept as an optional record of objections.

**Background.** Telling the debaters the background made no measurable difference.

### Phase 6: getting it ready for a server (22 December 2026)

- [x] Sign-in with one shared password, kept in a signed cookie. The decisions API and the live stream both need it. Production mode refuses to start without it.
- [x] Limits: new decisions per hour for each client address, and five sign-in attempts a minute.
- [x] Input and output tokens recorded per model, and the cost of each decision in dollars. A real debate-free decision cost $0.28.
- [x] An unanswered review expires after one day.
- [x] The Slack message is covered by tests against a fake Slack. It has not been sent to a real workspace.
- [x] A metrics endpoint for Prometheus.
- [x] The whole app runs in Docker. Checked in Chrome: sign-in, a real decision, cost shown, sign-out.

### Phase 7: memory and trustworthy research (23 December 2026)

- [x] Memory of past decisions. A new question gets lessons from similar past decisions whose real outcome was recorded. Matching is by shared words, then one model call judges relevance.
- [x] The research agent writes two or three search queries per task and merges the results.
- [x] Every source is rated high, medium or low, with a reason.
- [x] Facts carry numbered citations from the research through to the final text. Citations that point to no source are removed.
- [x] A decision whose research found no web sources waits for a person.
- [x] Checked in Chrome with a real decision: 7 citations, 8 rated sources, one lesson from an earlier decision. Cost $0.26.

Not measured: whether memory or citations improve answer quality.

### Not built

- [ ] Separate accounts for each person
- [ ] Dashboards and alerts on top of the metrics

### Known issues

- The Obsidian notes in `MADE/` still describe the original design.
- Results vary between runs: the same question can get different options.

## 6. Next steps

1. Publish: README, then a LinkedIn post.
2. Put it on a server with a live demo.
3. Score decisions against questions with known answers.

## 7. How to run it

Needs Docker, Python 3.12 or newer, uv and Node.

```bash
# from the project root, after copying .env.example to .env and adding keys
docker compose up -d postgres

cd backend
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload      # http://localhost:8000/docs

# in a second terminal, from the project root
cd frontend
npm install
npm run dev                                  # http://localhost:3000

# tests, from backend/
.venv/bin/python -m pytest
```

If port 3000 is in use, Next.js offers another port. Add that address to `CORS_ORIGINS` in `.env`, or the pages cannot reach the API.
