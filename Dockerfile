# ── Stage 1: Frontend build ─────────────────────────────────────────────────────
FROM node:22-slim AS frontend

WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci --legacy-peer-deps
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python app ────────────────────────────────────────────────────────
FROM python:3.12-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY backend/pyproject.toml backend/uv.lock ./
COPY backend/README.md ./
RUN uv sync --no-dev --frozen --no-install-project

COPY backend/src/ src/
COPY backend/alembic/ alembic/
COPY backend/alembic.ini ./
COPY backend/scripts/ scripts/
RUN uv sync --no-dev --frozen

COPY --from=frontend /app/frontend/dist frontend/dist

EXPOSE 8000

CMD ["uv", "run", "halo", "serve", "--host", "0.0.0.0", "--port", "8000"]
