# Setup

## You need

- Docker with Docker Compose
- Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/)
- Node.js 20 or newer
- An Anthropic API key (or a DeepSeek key) and a Tavily key

## Steps

```bash
cp .env.example .env      # add your keys
docker compose up -d postgres

cd backend
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

- API docs: http://localhost:8000/docs
- App: http://localhost:3000

## Everything in Docker

```bash
docker compose up --build postgres backend frontend
```

The backend applies the database migrations when it starts, and needs about half a minute before it answers. The frontend waits for it.

## Settings

| Setting | Meaning |
| --- | --- |
| `LLM_PROVIDER` | `anthropic` or `deepseek` |
| `LLM_MODEL` | For example `claude-sonnet-5-5` |
| `LLM_MAX_TOKENS` | Output limit per call, including thinking. Default 16000 |
| `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY` | The key for the provider you chose |
| `TAVILY_API_KEY` | Web search |
| `DEBATE_PRIVATE_RESEARCH` | Optional. `true` makes each debater run one web search of its own before the debate |
| `ACCESS_PASSWORD` | Optional. When set, visitors must sign in with it. Leave empty only on your own machine |
| `SECRET_KEY` | Signs the session cookie. Change it whenever `ACCESS_PASSWORD` is set |
| `SESSION_HOURS` | How long a sign-in lasts. Default 24 |
| `DECISIONS_PER_HOUR` | New decisions allowed per client address. Default 20 |
| `HUMAN_GATE_TIMEOUT_SECONDS` | An unanswered review expires after this. Default 86400 (one day) |
| `METRICS_TOKEN` | Optional. Lets Prometheus read `/api/v1/metrics` as a bearer token when a password is set |
| `APP_ENV` | `production` refuses to start without a password and a changed secret key |
| `DEBATER_MODELS` | Optional. A different model for some debaters, as JSON: `{"risk": "anthropic:claude-opus-5-5"}` |

## Checks

```bash
cd backend
.venv/bin/python -m pytest      # no keys needed
.venv/bin/ruff check app tests
```

A real decision costs roughly $0.50 on Claude Sonnet 5.5 with the debate, and about $0.30 without it. Each decision page shows its own cost.
