---
tags: [MADE, database, alembic, migrations, postgresql]
created: 2026-08-16
status: active
type: reference
---

# Alembic — Database Migrations

## The Git analogy (easiest way to understand it)

| Git | Alembic |
|-----|---------|
| Your code changes | Your models.py changes |
| `git add + git commit` | `alembic revision --autogenerate` |
| `git push` | `alembic upgrade head` |
| `.git/history` | `alembic/versions/` folder |
| Commit hash | Migration revision ID |

Just like Git tracks code history, Alembic tracks **database history**.

## The 4 files Alembic needs

```
backend/
├── alembic.ini          → database URL (edit once, forget)
├── alembic/
│   ├── env.py           → bridge between Alembic and models.py
│   ├── script.py.mako   → blank template for generating migrations (never touch)
│   └── versions/
│       └── abc123_initial_tables.py  ← Alembic wrote this for you
```

## The exact commands

```bash
# Generate migration (reads models.py, writes the difference as SQL)
alembic revision --autogenerate -m "description of what changed"

# Apply all pending migrations to PostgreSQL
alembic upgrade head

# Go back one migration (UNDO)
alembic downgrade -1

# See full migration history
alembic history

# See what's currently applied
alembic current
```

## The workflow when you change models.py

```
1. Change something in models.py (add column, new table, etc.)
2. alembic revision --autogenerate -m "add outcome column"
3. alembic upgrade head
4. Check pgAdmin — new column/table appears
```

> [!important] Your data is NEVER reset
> Alembic only adds what's new. Existing rows get `null` for new nullable columns. It NEVER drops your data unless you explicitly write a downgrade.

## Important: Alembic uses sync driver

Your app uses `asyncpg` (async). Alembic needs `psycopg2` (sync).
Both can point at the same PostgreSQL database — they're just different drivers.

```ini
# alembic.ini — uses psycopg2
sqlalchemy.url = postgresql+psycopg2://made:made@localhost:5432/made_db

# .env — uses asyncpg (for your FastAPI app)
DATABASE_URL=postgresql+asyncpg://made:made@localhost:5432/made_db
```

## Common errors and fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `KeyError: 'formatters'` | alembic.ini missing logging sections | Replace full alembic.ini with standard template |
| `config_section` AttributeError | Old Alembic API in env.py | Use `config.get_section(config.config_ini_section, {})` |
| `FileNotFoundError: script.py.mako` | Template missing | Create it manually |
| `Multiple top-level packages` | setuptools sees app/ and alembic/ | Add `[tool.setuptools.packages.find] include = ["app*"]` to pyproject.toml |

## Related Notes
- [[MADE - Database Schema]]
- [[MADE - Docker Setup]]
