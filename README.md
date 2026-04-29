# PPSM Portal

A web portal that replaces the manual PPSM (Ports, Protocols, and Services Management) `PPSM.xlsm` workbook workflow with a structured, auditable system supporting:

- PPSM request submission for ATO packages
- Field-level validation, risk scoring, and approval workflow
- Bidirectional import/export with the official PPSM Excel template
- Firewall change generation, dry-run/diff preview, approval-gated apply, and rollback
- Vendor-neutral firewall rule model with adapters (mock + Palo Alto Panorama skeleton)
- Drift detection between approved PPSM and live firewall state
- Immutable audit logging
- Role-based access control aligned with DoD review workflow

> **PPSM is the source of truth for approved firewall policy.** Drafts cannot generate production changes. Rules are never applied without explicit human approval.

## Repository layout

```
backend/                FastAPI application (Python 3.11)
frontend/               React + TypeScript + Vite SPA
infrastructure/         docker-compose, Kubernetes manifests, Helm chart
firewall-automation/    Adapter docs and lab harness
security-tests/         Authorization-bypass and abuse-case tests
docs/                   ADRs, RMF/ATO documentation, NIST 800-53 mapping
seed/                   Seed data and fixture workbooks
```

## Quick start (local dev)

```bash
make up              # docker-compose up -d (postgres, redis, backend, frontend, mock firewall)
make seed            # load demo users, system, PPSM package
make test            # run backend + frontend + security tests
make logs            # tail container logs
make down            # tear down
```

API: http://localhost:8000  ·  OpenAPI: http://localhost:8000/docs  ·  UI: http://localhost:5173

Default dev credentials are documented in `docs/USER_GUIDE.md`. **Change before any non-local use.**

## Architecture

See `docs/adr/` for architecture decisions and `docs/diagrams/` for the system, data flow, and PPSM workflow diagrams. Highlights:

- **Backend:** FastAPI (chosen for first-class OpenAPI, mature Excel libraries, pythonic SQLAlchemy)
- **DB:** PostgreSQL with Alembic migrations; append-only `audit_events` table
- **Queue:** Postgres-backed job queue (no Redis dependency required for queue logic, Redis used only for caching/rate-limit)
- **Auth:** Pluggable provider — local dev provider + OIDC adapter; SAML can be added without API changes
- **Frontend:** React 18 + TypeScript + Vite + TanStack Query
- **Deployment:** Docker Compose for dev; Kubernetes manifests + Helm chart for prod

## Operations

- **Backups:** `pg_dump` daily; `audit_events` exported to WORM storage. See `docs/BACKUP_RESTORE.md`.
- **Secrets:** Managed via environment variables sourced from a secrets store (Vault/SealedSecrets). See `docs/CONFIG_MGMT.md`.
- **Firewall credentials:** stored encrypted (AES-GCM, key from KMS/env) — never plaintext. See `backend/app/core/crypto.py`.
- **Logging:** Structured JSON logs; PII/credentials redacted at the formatter.
- **Monitoring:** Liveness/readiness at `/healthz` and `/readyz`. Prometheus metrics at `/metrics`.

## Security highlights (NIST 800-53 Rev. 5 mapping)

| Control | Where implemented |
|---|---|
| AC-2, AC-3, AC-5, AC-6 | `backend/app/core/security.py`, `backend/app/api/deps.py` (RBAC dependencies) |
| AU-2, AU-3, AU-8, AU-9 | `backend/app/services/audit.py`, append-only `audit_events` |
| AU-6 | `/api/v1/audit` API + reports |
| CA-7 | drift detection (`backend/app/services/drift.py`) |
| CM-2, CM-3, CM-5 | approval workflow + audit trail |
| CM-6 | configuration baseline in `infrastructure/` |
| IA-2, IA-5 | `backend/app/core/auth/` |
| SC-7 | boundary modeling + cross-boundary risk scoring |
| SC-8, SC-13 | TLS-only, AES-GCM at rest |
| SC-12 | key management abstraction |
| SI-2 | dependency scanning hooks in CI |
| SI-4 | audit + drift detection |
| SI-10 | input validation (`backend/app/services/validation.py`) |

Full mapping: `docs/rmf/NIST_800-53_MAPPING.md`.

## Status

This is an initial reference implementation. Core flows are functional end-to-end; some adapters (Cisco FMC, FortiManager, Palo Alto live application) are skeletons with clearly marked TODOs and tests against a mock surface. The mock adapter is fully functional and is what the test suite exercises.
