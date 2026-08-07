# MADE — Multi-Agent Decision Engine

> A production-grade system where specialised AI agents collaborate, debate, and reach consensus on complex decision problems.

## What makes this different

Most multi-agent projects are simple chains. MADE implements genuine agent coordination:

- **Plan-and-Execute orchestration** via LangGraph state machine with crash recovery
- **5 specialist agents** — Research, Reasoning, Critic, Risk, Synthesizer — running concurrently
- **Custom consensus engine** — structured debate protocol + confidence-weighted voting
- **Three-tier memory** — Redis working memory, ChromaDB episodic, semantic knowledge base
- **Human-in-the-loop gate** — Slack notifications for high-risk decisions
- **Full observability** — OpenTelemetry traces, Prometheus metrics, Grafana dashboards
- **Real-time streaming** — WebSocket + SSE streams agent activity token-by-token

## Architecture

```
Client (Next.js) → FastAPI WebSocket/REST
                        ↓
              Master Orchestrator (LangGraph)
                        ↓
         ┌──────────────────────────────────┐
         │         AGENT POOL               │
         │  Research · Reasoning · Critic   │
         │  Risk · Synthesizer              │
         └──────────────┬───────────────────┘
                        ↓
              Consensus Engine
         (Debate → Vote → Resolve)
                        ↓
    Memory (Redis + ChromaDB) · Tools · Comms Bus
                        ↓
    Observability (OTEL) · Human Gate · Decision Store (PostgreSQL)
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Orchestration | LangGraph, LangSmith |
| LLM | Anthropic Claude (claude-sonnet-4-6) |
| API | FastAPI, WebSocket, SSE |
| Frontend | Next.js 15, TypeScript, Tailwind CSS |
| Vector DB | ChromaDB |
| Cache / Comms | Redis |
| Database | PostgreSQL + SQLAlchemy |
| Observability | OpenTelemetry, Prometheus, Grafana |
| Code Execution | E2B sandbox |
| Search | Tavily |

## Getting started

```bash
git clone https://github.com/Shahzaib30/Multi-Agent-Decision-Engine
cd Multi-Agent-Decision-Engine
cp .env.example .env        # add your API keys
make dev                    # starts everything via docker-compose
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Build order

The project is built in 6 phases, each mapped to an architecture layer:

1. **Agents** — build and test each specialist agent independently
2. **Orchestration** — wire agents into the LangGraph state machine
3. **Consensus** — implement debate protocol + voting mechanism
4. **Infrastructure** — add three-tier memory + tool registry + comms bus
5. **Platform** — add observability + human gate + decision store
6. **Frontend** — build the Next.js dashboard with live agent streaming

## Project structure

```
├── backend/
│   └── app/
│       ├── api/            # Client Layer (FastAPI endpoints)
│       ├── orchestration/  # Master Orchestrator + LangGraph graph
│       ├── agents/         # 5 specialist agents
│       ├── consensus/      # Debate + Voting + Conflict resolution
│       ├── memory/         # Working + Episodic + Semantic memory
│       ├── tools/          # Tool Registry (search, code exec, etc.)
│       ├── communication/  # Redis Pub/Sub message bus
│       └── platform/       # Observability + Human Gate + Decision Store
└── frontend/               # Next.js 15 dashboard
```

## License
MIT
