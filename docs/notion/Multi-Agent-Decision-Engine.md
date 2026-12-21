# Multi-Agent-Decision-Engine

Status on 17 December 2026: the backend works in tests with scripted AI replies. The frontend is written but has not been checked in a browser. No run with the real AI yet.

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
| AI model | DeepSeek (`deepseek-flash`) | The key available now; the provider can be changed in settings |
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
- [x] Human review with one retry
- [x] Saving, listing and reading decisions
- [x] Live updates over WebSocket
- [x] Crash recovery
- [x] 65 automated tests passing

Crash recovery was tested on a real Postgres. The server was killed in the middle of a debate. After a restart the decision finished without repeating the planning or research.

### Written but not checked

- [ ] Frontend: passes type checks, but the production build has not finished and no page has been opened in a browser
- [ ] DeepSeek and Tavily: connected in code, never called for real. All tests use scripted AI replies
- [ ] Slack message when a review is needed
- [ ] Docker setup for the whole app

### Not built

- [ ] Memory of past decisions (Chroma)
- [ ] Login and rate limiting
- [ ] Code execution, calculator and document tools
- [ ] Monitoring (OpenTelemetry, Prometheus, Grafana)
- [ ] Time limit on human reviews

### Known issues

- The keys file is named `env` and must be `.env`. `TAVILY_KEY` inside it must be `TAVILY_API_KEY`.
- The linter reports 88 issues.
- The README, docs and Obsidian notes describe the old design and claim features that do not exist yet.
- None of the new work is committed to git.

## 6. Next steps

1. Fix the keys file and run a real decision with DeepSeek and Tavily
2. Finish the frontend build and check every page in a browser
3. Clean up the linter issues and update the README
4. Commit the work
5. Compare a single agent with the full debate on 20 to 30 questions, to see whether the debate really helps
6. Use recorded real-life outcomes to give more accurate agents a stronger vote

## 7. How to run it

Needs Docker, Python 3.12 or newer, uv and Node.

```bash
# from the project root, after fixing the keys file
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

Another program was using port 3000 on this computer on 17 December. If it still is, Next.js offers another port. Add that address to `CORS_ORIGINS` in `.env`, or the pages cannot reach the API.
