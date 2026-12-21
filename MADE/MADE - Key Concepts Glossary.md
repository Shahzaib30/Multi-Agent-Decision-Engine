---
tags: [MADE, concepts, glossary, reference, learning]
created: 2026-08-16
status: active
type: glossary
---

# Key Concepts Glossary

> Every term I didn't know when starting this project.

---

## Alembic
Database migration tool. Like Git but for your database schema.
Run `alembic revision --autogenerate` → generates SQL. Run `alembic upgrade head` → applies it.
→ [[MADE - Alembic Migrations]]

---

## ChromaDB
Vector database. Stores past decisions as mathematical embeddings (long arrays of numbers).
Enables semantic search: "find me decisions similar to this one."
Used for episodic memory in MADE.

---

## E2B
Sandboxed code execution. Lets AI agents run Python code safely in an isolated cloud VM.
If the agent writes `os.system("rm -rf /")` it only destroys the sandbox, not your server.
Skip this until agents are built.

---

## Human Approval Gate
A pause button. When `risk_score > 8.0`, the system stops and sends a Slack message to a human.
Waits for approve/reject before continuing.
Shows responsible AI thinking to interviewers.
Implemented in `backend/app/platform/human_gate.py`.

---

## JWT Token (JSON Web Token)
A digital wristband. You log in once → server gives you a token. Every API request sends the token → server verifies it without asking for your password again.
Add this last — build the core system first without auth.

---

## LangGraph
Orchestration framework from LangChain. Builds stateful agent pipelines as a graph (nodes + edges).
Why not CrewAI: LangGraph has checkpointing, conditional edges, LangSmith integration, and full control. CrewAI is easier but hides the internals.
Used for: `MasterOrchestrator` in `backend/app/orchestration/`.

---

## LangSmith
LLM debugging dashboard. Shows every prompt sent and every response received from the LLM.
Set `LANGCHAIN_TRACING_V2=true` in `.env` → it just works automatically.
**Turn this on from day 1** — saves hours of debugging.

---

## Max Tokens
The maximum length of text the AI can output. `max_tokens=4096` means the agent stops after 4096 tokens (~3000 words). Too low → agent gets cut off mid-sentence. Too high → costs more. 4096 is a safe default.

---

## Nginx
Reverse proxy. Sits in front of FastAPI (port 8000) and Next.js (port 3000). User visits `yourdomain.com` — Nginx routes `/api` to FastAPI, everything else to Next.js.
Only needed for production deployment. Ignore during development.

---

## OpenTelemetry (OTEL) / OTLP
Distributed tracing. Records every agent action, LLM call, and tool invocation as a "span" with timing and attributes. Like CCTV for your code. OTLP is the protocol for sending trace data to a storage system.
Add in Phase 5 (Platform layer).

---

## PostgreSQL
Relational database. Permanent, structured, queryable storage. Handles multiple concurrent writes (unlike SQLite). Used for the decisions and agent_results tables.

---

## Prometheus + Grafana
Prometheus = silent data collector (visits `/metrics` every 15 seconds, saves numbers over time).
Grafana = dashboard that turns those numbers into charts.
Together: "how long do decisions take?", "which agent uses the most tokens?", "error rate over time?"
Add in Phase 5.

---

## Redis
In-memory database. Blazing fast (RAM, not disk). Used for 3 things in MADE:
1. **Working memory** — agent scratchpads during a decision (expires after 2 hours)
2. **Pub/Sub streaming** — publishes agent events → WebSocket forwards them to browser
3. **Rate limiting** — counts requests per client per minute

---

## Slack Webhook
A URL that sends a message to Slack when you POST to it. Used by the Human Gate to notify a human when a high-risk decision needs approval. Just 5 lines of Python.

---

## SQLAlchemy
ORM (Object-Relational Mapper). You write Python classes → SQLAlchemy translates them into SQL tables and queries. You never write raw SQL.

---

## Tavily
Search API designed for AI agents. Like Google but returns clean text content instead of HTML with ads and menus. Used by the Research Agent. 1000 free searches/month.

---

## WebSocket
A persistent two-way connection between browser and server. Unlike normal HTTP (request → response → done), WebSocket stays open so the server can push data to the browser at any time. Used to stream live agent activity to the Next.js dashboard.

---

## ORM (Object-Relational Mapper)
The concept behind SQLAlchemy. Lets you work with database tables as Python classes instead of writing SQL strings. `Decision` class → `decisions` table. `decision.agent_results` → automatically queries the database.

---

## ForeignKey
A column that links one table to another. `agent_results.decision_id` is a ForeignKey to `decisions.id`. PostgreSQL enforces this — you can never have an agent result without a parent decision.

---

## Alembic `nullable` rules (quick ref)
```python
nullable=True  → Mapped[Optional[type]]  # can be None
nullable=False → Mapped[type]            # always has a value
default={}     → WRONG (shared object)
default=dict   → CORRECT (fresh per row)
```

---

## Related Notes
- [[MADE - Project Overview]]
- [[MADE - Database Schema]]
- [[MADE - Alembic Migrations]]
