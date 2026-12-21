---
tags: [MADE, project, overview, agentic-ai]
created: 2026-08-16
status: active
type: overview
---

# MADE — Multi-Agent Decision Engine

> A production-grade system where specialised AI agents collaborate, debate, and reach consensus on complex decision problems.

## The one-sentence pitch
Most multi-agent projects are simple chains. MADE implements genuine agent **coordination** — agents debate, vote, and resolve conflicts rather than just running in sequence.

## The Law Firm Mental Model
The easiest way to remember the architecture:

| Law Firm | MADE |
|----------|------|
| Reception desk | [[MADE - Client Layer\|Client Layer]] — FastAPI receives requests |
| Lead attorney | [[MADE - Orchestration\|Orchestration Core]] — LangGraph plans and assigns |
| Specialist lawyers | [[MADE - Agent Pool\|Agent Pool]] — 5 agents do the actual analysis |
| Deliberation room | [[MADE - Consensus Engine\|Consensus Engine]] — debate + vote |
| Filing cabinet + phones | [[MADE - Infrastructure\|Infrastructure]] — memory + tools + comms |
| CCTV + compliance + records | [[MADE - Platform Layer\|Platform Layer]] — observability + human gate + DB |

## Why this impresses interviewers
- Not just a wrapper — genuinely custom coordination logic
- **Debate protocol** with forced acknowledgment rule
- **Three-tier memory** (Redis → ChromaDB → knowledge base)
- **Human-in-the-loop gate** — shows responsible AI thinking
- **LangGraph** (not CrewAI) — shows you understand the tradeoffs
- Full observability — shows production mindset

> [!tip] Interview talking point
> "I evaluated CrewAI but its hub-and-spoke model and lack of native checkpointing made it unsuitable for the custom consensus engine I needed."

## Tech Stack
| Layer | Technology | Why |
|-------|-----------|-----|
| LLM | Anthropic Claude (claude-sonnet-4-6) | Best reasoning quality |
| Orchestration | LangGraph | Stateful, checkpointing, conditional edges |
| API | FastAPI + WebSocket + SSE | Async, streaming, production-ready |
| Frontend | Next.js 15 | App Router, TypeScript, streaming |
| Vector DB | ChromaDB | Episodic memory, semantic search |
| Cache + Comms | Redis | Working memory + Pub/Sub streaming |
| Database | PostgreSQL | Permanent storage, relational queries |
| Observability | OpenTelemetry + Prometheus + Grafana | Production monitoring |
| LLM Tracing | LangSmith | Prompt/response debugging |
| Search | Tavily | Clean web search for Research Agent |

## Build Order (phase by phase)
1. **Phase 1** — Agent Pool (start with Research Agent)
2. **Phase 2** — Orchestration (LangGraph state machine)
3. **Phase 3** — Consensus Engine (debate + vote — the unique part)
4. **Phase 4** — Infrastructure (memory + tools)
5. **Phase 5** — Platform (observability + human gate)
6. **Phase 6** — Next.js frontend

## Repository
`~/Agentic-AI/Multi-Agent-Decision-Engine/`

## Related Notes
- [[MADE - Database Schema]]
- [[MADE - Docker Setup]]
- [[MADE - Key Concepts Glossary]]
- [[MADE - Data Flow Scenario]]
- [[MADE - Daily Workflow]]
