# ADR 0003: Audit log immutability

Status: accepted
Date: 2026-04-29

## Context

AU-9 requires protection of audit information. We can't fully prevent a DBA from rewriting a row, but we can make tampering detectable.

## Decision

`audit_events` is append-only at the application layer (no UPDATE/DELETE endpoints; service helpers raise on attempts). Each row carries a `prev_hash` and `row_hash` (SHA-256 over canonicalized fields + `prev_hash`), forming a hash chain per tenant. A periodic job verifies the chain and emits a verification event. Backups go to WORM storage.

## Consequences

- Tampering anywhere in the chain breaks verification at the next checkpoint.
- The hash chain adds ~80 bytes per row; acceptable.
- Restoring a single row from backup is no longer possible without re-verifying the chain; documented in the runbook.
