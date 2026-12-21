---
tags: [MADE, workflow, daily, commands, reference]
created: 2026-08-16
status: active
type: reference
---

# Daily Workflow

## Every morning (3 commands)

```bash
# 1 — start databases
docker compose start postgres redis pgadmin

# 2 — activate Python environment
conda activate made

# 3 — go to backend
cd ~/Agentic-AI/Multi-Agent-Decision-Engine/backend
```

## Every evening (1 command)

```bash
docker compose stop
```

## Running the FastAPI server

```bash
# Make sure you're in backend/ with (made) env active
uvicorn app.main:app --reload

# Test it works
curl localhost:8000/api/v1/health
# → {"status": "ok", "service": "MADE"}

# API docs (auto-generated)
# open localhost:8000/docs
```

## Alembic (database changes)

```bash
# After changing models.py:
alembic revision --autogenerate -m "describe what changed"
alembic upgrade head

# Other useful commands:
alembic history    # see all migrations
alembic current    # see what's applied
alembic downgrade -1  # undo last migration
```

## Installing new Python libraries

```bash
# 1 — add it to backend/pyproject.toml under dependencies
# 2 — reinstall
uv pip install -e ".[dev]"
```

## Checking what's running

```bash
docker ps              # see all running containers
docker compose logs postgres   # see PostgreSQL logs
docker compose logs redis      # see Redis logs
```

## pgAdmin
URL: `localhost:5050`
Login: `admin@made.com` / `admin`

## Project paths
```
Project root:  ~/Agentic-AI/Multi-Agent-Decision-Engine/
Backend:       ~/Agentic-AI/Multi-Agent-Decision-Engine/backend/
Frontend:      ~/Agentic-AI/Multi-Agent-Decision-Engine/frontend/
Obsidian vault:~/Agentic-AI/Multi-Agent-Decision-Engine/MADE/
```

## Environment variables
Located at: `~/Agentic-AI/Multi-Agent-Decision-Engine/.env`
Must have: `ANTHROPIC_API_KEY`, `DATABASE_URL`, `REDIS_URL`

## Build progress tracker

- [x] Project structure created
- [x] PostgreSQL + Redis + pgAdmin running in Docker
- [x] Conda environment `made` set up
- [x] All libraries installed
- [x] Database schema (4 tables) designed
- [x] Alembic configured
- [ ] Alembic migration run (tables created in PostgreSQL)
- [ ] Research Agent (Phase 1)
- [ ] Reasoning Agent
- [ ] Critic Agent
- [ ] Risk Agent
- [ ] Synthesizer Agent
- [ ] LangGraph Orchestrator (Phase 2)
- [ ] Consensus Engine — debate + vote (Phase 3)
- [ ] Memory System — Redis + ChromaDB (Phase 4)
- [ ] Platform — observability + human gate (Phase 5)
- [ ] Next.js frontend (Phase 6)

## Related Notes
- [[MADE - Project Overview]]
- [[MADE - Docker Setup]]
- [[MADE - Database Schema]]
