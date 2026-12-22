FROM python:3.13-slim

WORKDIR /app
RUN pip install --no-cache-dir uv

# Dependencies first, so editing code does not reinstall them
COPY pyproject.toml ./
COPY app ./app
RUN uv pip install --system --no-cache -e ".[dev]"

COPY . .
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
