# ADR 0001: Backend stack — FastAPI

Status: accepted
Date: 2026-04-29

## Context

Need a backend for a DoD-leaning enterprise web app with strong OpenAPI generation, Excel I/O, vendor SDKs for firewall (Palo Alto, Cisco, Fortinet) reachable from Python, and good ergonomics for adding RBAC, validation, and async background jobs.

## Decision

Use **FastAPI** (Python 3.11) with SQLAlchemy 2.x, Alembic, Pydantic v2, openpyxl for Excel I/O.

## Alternatives considered

- **Go (chi/echo + sqlc):** Stronger static typing and runtime perf, but Excel I/O ecosystem (excelize) is workable but less mature than openpyxl, and most firewall vendor SDKs assume Python. Rejected.
- **Rust (axum + sqlx):** Best performance and safety, but slowest velocity; Excel and vendor SDK story weakest. Rejected for v1; reconsidered if perf becomes an issue.
- **Node + NestJS:** Acceptable, but Python wins on Excel + firewall SDK ecosystem.

## Consequences

- Pydantic provides input validation; we still enforce server-side authorization separately.
- Async tasks use a Postgres-backed queue (table `job_queue`) to avoid an additional broker dependency.
- We accept a GIL, mitigated by running multiple uvicorn workers for prod.
