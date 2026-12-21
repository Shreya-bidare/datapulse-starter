
# DataPulse Platform Guide

## 1. Introduction

DataPulse is an Automated Data Quality Monitoring Platform.

Its purpose is to ingest datasets, validate data quality, store monitoring results, identify data issues and assist users with investigating incidents.

## 2. Technology Stack

Backend: Python and FastAPI.

Database: PostgreSQL.

Data Processing: Python, DuckDB and PyArrow.

Data Storage Format: Apache Parquet.

Validation Configuration: YAML.

Frontend: React and Vite.

Deployment: Docker and Docker Compose.

## 3. Architecture

DataPulse consists of the following components:

### Data Pipeline
Processes incoming monthly NYC Yellow Taxi datasets.

### Quality Engine
Executes YAML-based data validation rules and produces quality reports.

### PostgreSQL Database
Stores datasets, data loads, quality checks, incidents, users and audit logs.

### FastAPI Backend
Exposes REST APIs to interact with the platform.

### Authentication
Uses JWT tokens to authenticate users and role-based access control to restrict operations.

### RAG Knowledge Base
Allows users to ask questions about dataset documentation, quality rules and data contracts.

### AI Incident Agent
Investigates data quality failures, retrieves supporting documentation and drafts incident recommendations.

### React Dashboard
Provides a user interface for monitoring data quality and managing incidents.

## 4. Data Storage Layers

### Bronze
Contains raw ingested datasets.

### Silver
Contains cleaned and standardized datasets.

### Gold
Contains quality reports, validation results and monitoring metrics.

## 5. Database Tables

### datasets
Stores dataset metadata.

### data_loads
Stores information about individual dataset ingestion runs.

### quality_checks
Stores the results of individual validation rules.

### incidents
Stores data quality incidents and their recommendations.

### users
Stores user accounts, password hashes and roles.

### audit_logs
Records important user actions for accountability.

## 6. API Endpoints

### Authentication

POST /api/auth/register

Creates a user account.

POST /api/auth/login

Authenticates a user and returns a JWT access token.

### Data Loads

GET /api/data-loads/

Retrieves data load records. Requires authentication.

### Quality Checks

GET /api/quality-checks/

Retrieves quality check results. Requires authentication.

GET /api/quality-checks/summary

Returns aggregated quality statistics. Requires authentication.

POST /api/quality-checks/

Creates a quality check. Requires admin or data_engineer role.

### Incidents

POST /api/incidents/draft

Creates an incident draft.

PATCH /api/incidents/{incident_id}/approve

Approves or rejects an incident. Requires admin role.

### Audit Logs

GET /api/audit-logs/

Retrieves audit history. Requires admin role.

## 7. User Roles

Admin:
Can access protected administrative operations, including incident approvals and audit logs.

Data Engineer:
Can create quality checks and perform permitted data operations.

Viewer:
Can view monitoring information but cannot perform restricted administrative actions.

## 8. AI Investigation Workflow

The AI Incident Agent is designed to:

1. Retrieve failed quality check results.
2. Compare affected data loads.
3. Search relevant documentation through RAG.
4. Identify potential causes.
5. Draft an incident report.
6. Recommend an appropriate next action.

A human must review consequential decisions before they are approved.

## 9. Auditability

Important operations should record:
- User identity.
- Action performed.
- Relevant details.
- Timestamp.

This provides traceability for administrative decisions.

## 10. Expected Outcome

DataPulse aims to provide a centralized platform for automated data quality monitoring, explainable incident investigation and human-controlled data governance.
