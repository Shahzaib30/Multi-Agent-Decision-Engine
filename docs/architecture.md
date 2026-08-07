# MADE Architecture

See the main README for the high-level overview.
This file documents implementation decisions and trade-offs.

## Why LangGraph over CrewAI
- Native state machine with checkpointing (survive crashes, resume mid-run)
- Conditional edges enable the Human Gate integration naturally
- LangSmith provides LLM-specific observability out of the box
- Full control over the consensus and debate protocol (not possible in CrewAI)

## Agent Communication
Agents communicate via the Redis Pub/Sub MessageBus, not directly.
This keeps the system loosely coupled — adding a new agent type
requires zero changes to existing agents.

## Memory Architecture
Three tiers are intentional:
- Working Memory (Redis) → ephemeral, fast, in-session only
- Episodic Memory (ChromaDB) → semantic search across past decisions
- Semantic Memory (ChromaDB, separate collection) → curated knowledge base

## Consensus Design
The debate protocol is the most novel part of the system.
The "forced acknowledgment" rule (agents must acknowledge the strongest opposing point)
is inspired by Constitutional AI debate research and prevents agents from
talking past each other.
