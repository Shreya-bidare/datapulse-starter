# DataPulse — Automated Data Quality Monitoring

Starter scaffold for assignment UBI-EC27-39.

## Start locally
1. Install Docker Desktop.
2. Copy `.env.example` to `.env` if you want to customize settings.
3. Run `docker compose up --build`.
4. Open the frontend at http://localhost:5173.
5. Open FastAPI Swagger at http://localhost:8000/docs.
6. Health endpoint: http://localhost:8000/health.

## Current scaffold
- React + Vite frontend
- FastAPI backend with `/health`
- PostgreSQL with pgvector image
- Docker Compose orchestration

## Planned implementation order
1. Data ingestion and Bronze/Silver/Gold pipeline
2. YAML-driven data quality checks and score history
3. PostgreSQL schema and FastAPI endpoints/authentication
4. RAG ingestion, retrieval, citations and evaluation
5. Quality Incident Agent and approval gate
6. Dashboard, tests, CI, runbook and presentation

Do not commit `.env`, API keys, passwords, or downloaded raw datasets.
