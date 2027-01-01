# DataPulse

### Automated Data Quality Monitoring & AI-Powered Investigation Platform

DataPulse is a full-stack data quality monitoring platform designed to process monthly NYC Yellow Taxi datasets, evaluate data quality, identify anomalies, and assist users with investigating data issues through Retrieval-Augmented Generation (RAG) and an AI-powered agent.

It combines a Bronze–Silver–Gold data pipeline, configurable validation rules, a REST API, an interactive dashboard, and an AI investigation layer in one local-first application.

---

## Project Overview

Data quality issues can go unnoticed in large datasets, leading to unreliable analytics and incorrect business decisions.

DataPulse addresses this problem by providing:

- Automated data cleaning and transformation.
- Configurable data quality validation.
- Monthly data-load monitoring and comparison.
- AI-powered investigation with contextual documentation retrieval.
- Incident drafting and role-based approval.
- Audit logging for important administrative actions.

**The goal:** Make data quality issues easier to detect, understand, investigate, and manage.

## Key Features

### 1. Data Engineering Pipeline

Implements a Bronze–Silver–Gold architecture:

| Layer | Purpose |
|---|---|
| Bronze | Stores raw monthly Parquet files. |
| Silver | Contains cleaned and standardized records. |
| Gold | Stores quality evaluation reports and metrics. |

**Technologies:** DuckDB, PyArrow, Python and Parquet.

### 2. Configurable Data Quality Engine

Uses YAML-based configuration to define and execute 11 data quality rules.

Checks include:

- Null value validation.
- Negative fare and distance detection.
- Invalid timestamp detection.
- Duplicate record detection.
- Ingestion freshness.
- Monthly row-count variation.

Each rule produces a result with status, severity and supporting details.

### 3. Interactive Monitoring Dashboard

Built using React and Vite.

The dashboard provides:

- Monthly data-load overview.
- Quality scores and validation results.
- Load-level diagnostics.
- Incident management.
- AI investigation interface.
- Audit and activity visibility.

### 4. Retrieval-Augmented Generation (RAG)

DataPulse includes a documentation-based knowledge assistant.

**Workflow:**

1. Project documentation is divided into chunks.
2. Sentence-transformer embeddings are generated.
3. Embeddings are stored in PostgreSQL using pgvector.
4. Relevant documentation is retrieved through similarity search.
5. Ollama generates a grounded response using retrieved context.

**Technologies:**
- all-MiniLM-L6-v2
- PostgreSQL and pgvector
- Ollama (llama3.2:3b)

Responses include source references, with an abstention mechanism when sufficient evidence is unavailable.

### 5. AI-Powered Investigation Agent

The agent investigates data quality issues using four tools:

| Tool | Responsibility |
|---|---|
| `get_load_results` | Retrieves load and quality-check results. |
| `compare_profiles` | Compares monthly row counts. |
| `search_docs` | Retrieves relevant knowledge-base documentation. |
| `draft_incident` | Creates a pending incident draft. |

Agent executions are stored with their tool steps and outputs for traceability.

**Human-in-the-loop design:** The agent can recommend actions and draft incidents, but cannot independently approve incidents or quarantine data. Incident approval is restricted to administrators.

### 6. Authentication and Access Control

- JWT-based authentication.
- Argon2 password hashing.
- Role-based authorization.
- Admin-only incident approval and rejection.
- Audit logging for administrative actions.

---

## System Architecture

```mermaid
flowchart TD
    A[NYC Yellow Taxi Parquet Data] --> B[Bronze Layer]
    B --> C[DuckDB + PyArrow]
    C --> D[Silver Layer]
    D --> E[YAML Quality Rules]
    E --> F[Gold Quality Reports]
    F --> G[(PostgreSQL)]

    H[React + Vite Dashboard] --> I[FastAPI Backend]
    I --> G

    I --> J[RAG Knowledge Assistant]
    J --> K[Sentence Transformers]
    K --> L[pgvector]
    J --> M[Ollama LLM]

    I --> N[AI Investigation Agent]
    N --> O[Agent Tools]
    O --> G
    O --> J
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Vector Search | pgvector |
| Data Processing | DuckDB, PyArrow, Parquet |
| Data Validation | YAML, Python |
| Embeddings | Sentence Transformers |
| LLM | Ollama, Llama 3.2 |
| Authentication | JWT, Argon2 |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |
| CI/CD | GitHub Actions |

---

## Project Structure

```text
datapulse-starter/
│
├── backend/
│   └── app/
│       ├── routers/
│       ├── knowledge/
│       ├── agent.py
│       ├── agent_tools.py
│       ├── models.py
│       ├── auth.py
│       └── main.py
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── Dockerfile
│   └── vite.config.js
│
├── pipeline/
│   ├── rules/
│   │   └── quality_rules.yaml
│   └── scripts/
│
├── tests/
│
├── docs/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── docker-compose.yml
├── .env.example
└── README.md
```

## Getting Started

### Prerequisites

- Git
- Docker Desktop with Docker Compose
- Python 3.11 (for running scripts and tests outside containers)
- Node.js (for local frontend development)
- Ollama (optional, for local LLM functionality)

### 1. Clone the repository

```bash
git clone https://github.com/Shreya-bidare/datapulse-starter.git

cd datapulse-starter
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Configure the required environment variables in `.env`.

Never commit your actual `.env` file or secrets.

### 3. Start the application

```bash
docker compose up --build
```

### 4. Access the application

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger API Docs | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

### 5. Optional: Start the local LLM

Install Ollama and pull the model:

```bash
ollama pull llama3.2:3b
```

Ensure the backend can reach the Ollama service.

---

## Data Pipeline Execution

The pipeline processes one month at a time.

```bash
python pipeline/scripts/clean_data.py 2025-01
```

Evaluate configured quality rules:

```bash
PYTHONPATH=.:backend python pipeline/scripts/evaluate_rules.py 2025-01
```

Persist results:

```bash
PYTHONPATH=.:backend python pipeline/scripts/save_results_to_db.py 2025-01
```

Replace `2025-01` with the required dataset month.

**Dataset:** NYC TLC Yellow Taxi Trip Records.

Raw monthly Parquet files are supplied separately and are not committed to this repository.

---

## Testing and Evaluation

### Backend Testing

Latest recorded project results:

| Metric | Result |
|---|---:|
| Backend tests passed | 94 |
| Code coverage | 70% |
| Configured quality rules | 11 |
| Monthly local data loads | 12 |
| CI backend tests | Passed |
| CI frontend build | Passed |

### RAG Evaluation

The evaluation set contains 15 questions:

| Evaluation metric | Result |
|---|---:|
| Answerable questions | 12 |
| Retrieval hits | 12/12 |
| Unanswerable questions | 3 |
| Correct abstentions | 3/3 |
| Fully correct answers in manual review | 10/12 |

Manual review identified two partially complete answers. Retrieval performance and answer correctness are evaluated separately.

### Databricks Processing

A Databricks execution processed a stratified sample of the monthly taxi dataset.

- Bronze records: 48,722,602
- Sampled records: 4,873,894
- Sample size: approximately 10%
- Gold quality results generated across 12 months.

---

## Continuous Integration

GitHub Actions automates the following checks:

1. Backend dependency installation.
2. PostgreSQL test-service setup.
3. Backend pytest execution with coverage.
4. Frontend dependency installation.
5. Frontend production build.

Both backend and frontend CI jobs passed on the latest verified project commit.

---

## Security and Responsible AI

DataPulse incorporates several safeguards:

- JWT-based authentication.
- Password hashing using Argon2.
- Role-based access control.
- Admin-only incident approval.
- Audit logging.
- Source-grounded RAG responses.
- Agent execution traces.
- Human approval for incident actions.

The application is designed as a local development and demonstration platform. Production deployment requires additional security hardening.

---

## Known Limitations

The current implementation has several areas for improvement:

- Monthly pipeline execution is initiated manually.
- Raw Parquet datasets are not included in the repository.
- Full end-to-end testing is not implemented.
- RAG responses can occasionally be partially complete.
- Database schema migrations are not yet managed through Alembic.
- Production deployment and monitoring are outside the current implementation.

These limitations are documented rather than presented as completed functionality.

---

## Future Enhancements

| Priority | Enhancement |
|---|---|
| 1 | Automated pipeline scheduling. |
| 2 | Expanded data quality test coverage. |
| 3 | Improved RAG answer evaluation and citation verification. |
| 4 | Stronger reproducibility and checksum validation. |
| 5 | Database migrations and schema constraints. |
| 6 | Production deployment and monitoring. |
| 7 | More comprehensive end-to-end testing. |

---
## Application Screenshot
![DataPulse Dashboard](docs/screenshots/Screenshot%202027-01-01%20at%207.28.48%E2%80%AFPM.png)

### Data Loads

![Data Loads](docs/screenshots/data-loads.png)
### RAG Assistant

![RAG Assistant](docs/screenshots/rag-assistant.png)

### AI Investigation Agent

![AI Agent](docs/screenshots/ai-agent.png)

## Project Information

**Project:** DataPulse – Automated Data Quality Monitoring Platform

**Assignment:** UsefulBI Corporation – Pre-Onboarding Engineering Challenge 2027

**Track:** Data Platform Engineering

**Repository:** [datapulse-starter](https://github.com/Shreya-bidare/datapulse-starter)

**Author:** Shreya Bidare

---

*DataPulse demonstrates the integration of data engineering, full-stack development, retrieval-augmented generation, AI agents, and responsible human-in-the-loop workflows.*
