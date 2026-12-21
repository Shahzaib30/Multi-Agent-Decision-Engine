---
tags: [MADE, structure, files, reference]
created: 2026-08-16
status: active
type: reference
---

# Project Structure

## Root level files

| File | Purpose |
|------|---------|
| `.env.example` | Template for secret config — copy to `.env` and fill in API keys |
| `.gitignore` | Files Git never tracks (`.env`, `__pycache__`, `node_modules`) |
| `docker-compose.yml` | Starts all services with one command |
| `Makefile` | Shortcut commands (`make dev`, `make test`) |
| `README.md` | GitHub front page — first thing interviewers read |

## Backend structure

```
backend/
├── pyproject.toml       → all Python dependencies listed here
├── alembic.ini          → Alembic database URL config
├── alembic/
│   ├── env.py           → connects Alembic to models.py
│   ├── script.py.mako   → migration file template (never touch)
│   └── versions/        → generated migration files live here
│
└── app/
    ├── main.py          → FastAPI app entry point
    ├── config.py        → reads .env, gives settings to whole app
    │
    ├── api/             → CLIENT LAYER — receives requests
    │   └── v1/
    │       ├── router.py       → combines all endpoints
    │       ├── decisions.py    → POST/GET /decisions
    │       ├── health.py       → GET /health
    │       └── websocket.py    → WS /ws/{trace_id}
    │
    ├── orchestration/   → ORCHESTRATION CORE — plans and coordinates
    │   ├── master_orchestrator.py
    │   ├── task_decomposer.py
    │   ├── agent_router.py
    │   └── graph/
    │       ├── state.py   → DecisionState TypedDict (flows through all nodes)
    │       ├── nodes.py   → what each step does
    │       └── edges.py   → which step runs next (conditional logic)
    │
    ├── agents/          → AGENT POOL — do the actual analysis
    │   ├── base.py            → parent class, AgentResult schema
    │   ├── research_agent.py  → web search + RAG (BUILD FIRST)
    │   ├── reasoning_agent.py → chain-of-thought
    │   ├── critic_agent.py    → adversarial review
    │   ├── risk_agent.py      → uncertainty scoring
    │   └── synthesizer_agent.py → merges all results
    │
    ├── consensus/       → CONSENSUS ENGINE — debate + vote
    │   ├── debate_protocol.py    → multi-round argumentation
    │   ├── voting_mechanism.py   → weighted confidence voting
    │   └── conflict_resolver.py  → handles ties, escalates
    │
    ├── memory/          → MEMORY SYSTEM
    │   ├── working_memory.py   → Redis, per-session, expires 2hr
    │   ├── episodic_memory.py  → ChromaDB, past decisions
    │   └── semantic_memory.py  → knowledge base
    │
    ├── tools/           → TOOL REGISTRY
    │   ├── registry.py       → central catalog of tools
    │   ├── web_search.py     → Tavily wrapper
    │   ├── code_executor.py  → E2B sandbox
    │   └── calculator.py     → safe math
    │
    ├── communication/   → COMMS BUS
    │   ├── message_bus.py    → Redis Pub/Sub
    │   └── schemas.py        → typed event schemas
    │
    ├── platform/        → PLATFORM LAYER
    │   ├── observability.py  → OpenTelemetry setup
    │   ├── human_gate.py     → Human approval workflow
    │   └── decision_store.py → saves to PostgreSQL
    │
    └── db/
        ├── models.py    → SQLAlchemy ORM models (4 tables)
        └── session.py   → database connection factory
```

## Key file relationships

```
.env → config.py → everything else reads settings via get_settings()

models.py → alembic reads this → generates migration → creates PostgreSQL tables

main.py → includes api/v1/router.py → all endpoints available

state.py → flows through every node in nodes.py
nodes.py → uses agents/ + consensus/ + platform/
edges.py → decides which node runs next based on state values
```

## Related Notes
- [[MADE - Project Overview]]
- [[MADE - Database Schema]]
- [[MADE - Daily Workflow]]
