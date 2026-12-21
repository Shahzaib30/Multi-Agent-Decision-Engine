---
tags: [MADE, docker, postgresql, redis, pgadmin, devops]
created: 2026-08-16
status: active
type: reference
---

# Docker Setup

## Services and what they do

| Service | Port | Purpose |
|---------|------|---------|
| `postgres` | 5432 | Main database — permanent storage |
| `redis` | 6379 | Cache + working memory + pub/sub streaming |
| `pgadmin` | 5050 | Visual database browser (browser UI) |
| `chroma` | 8001 | Vector DB for episodic memory |
| `prometheus` | 9090 | Metrics collection |
| `grafana` | 3001 | Metrics dashboard |

## Daily commands

```bash
# Morning — start working
docker compose start postgres redis pgadmin

# Evening — done for the day
docker compose stop

# Check what's running
docker ps
```

> [!warning] Commands to know
> - `docker compose stop` → pauses containers, DATA SAFE
> - `docker compose start` → wakes them back up
> - `docker compose down` → removes containers (data volume survives)
> - `docker compose down -v` → ⚠️ DELETES containers AND all data permanently

## Connect to PostgreSQL in pgAdmin

URL: `localhost:5050`
Login: `admin@made.com` / `admin`

Add new server:
- Host: `postgres` (not localhost — inside Docker use service name)
- Port: `5432`
- Username: `made`
- Password: `made`
- Database: `made_db`

## Connect via psql CLI (no pgAdmin needed)

```bash
docker exec -it multi-agent-decision-engine-postgres-1 psql -U made -d made_db

# Inside psql:
\dt              # list all tables
\d decisions     # describe decisions table
\q               # quit
```

## Start only the services you need (dev mode)

```bash
# Just DB + cache + admin panel (what you need daily)
docker compose start postgres redis pgadmin

# Start everything (when testing full stack)
docker compose up -d
```

## YAML gotcha — always use `docker compose` (space, not hyphen)

```bash
# Old broken way (docker-compose v1)
docker-compose up postgres redis -d   # ← might fail with YAML errors

# New correct way (docker compose v2 — built into Docker)
docker compose up postgres redis -d   # ← always use this
```

## Related Notes
- [[MADE - Daily Workflow]]
- [[MADE - Project Overview]]
