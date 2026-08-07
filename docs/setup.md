# Setup Guide

## Prerequisites
- Docker + Docker Compose
- Python 3.11+
- Node.js 20+
- API keys (see .env.example)

## Quick start
```bash
cp .env.example .env
# fill in your API keys in .env
make dev
```

Backend docs: http://localhost:8000/docs
Frontend:     http://localhost:3000
Grafana:      http://localhost:3001

## Run backend only (no Docker)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install uv && uv pip install -e ".[dev]"
cp ../.env.example ../.env   # fill in keys
uvicorn app.main:app --reload
```
