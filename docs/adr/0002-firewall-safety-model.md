# ADR 0002: Firewall change safety model

Status: accepted
Date: 2026-04-29

## Context

Approved PPSM flows must drive firewall changes. Auto-applying is unacceptable in DoD enclaves.

## Decision

Two-phase, vendor-neutral pipeline:

1. **Generate** — translate approved flow into internal `RuleSet`. Produces a deterministic, signed payload.
2. **Preview** — adapter computes diff against current device state (read-only).
3. **Approval gate** — `Firewall Implementer` role explicitly approves the diff. Until then, applying is a 403.
4. **Apply** — adapter writes change inside a change window. Adapter must implement rollback. The change is committed only after a post-change verification step.

A `dry_run` flag is honored at every adapter call. Mock adapter implements the full contract for tests.

## Consequences

- Drafts cannot drive any device traffic — `RuleSet` generation is gated by `ppsm_request.status >= APPROVED_FOR_IMPLEMENTATION`.
- Credentials never appear in code or logs; the credential store is encrypted and the connection test is the only path that decrypts.
- Rollback plan is generated at preview time and stored alongside the approval, so it survives operator turnover.
