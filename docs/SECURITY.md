# Security Notes

## Trust boundaries

- Browser ↔ Ingress (TLS-only, SC-8)
- Ingress ↔ Backend (cluster-internal; mTLS recommended via service mesh)
- Backend ↔ Postgres (cluster-internal; password from secret store; consider client cert auth)
- Backend ↔ Firewall device (out-of-band management network; credentials encrypted at rest)

## Authentication

JWT bearer tokens with `iss` and `aud` claims, expire after `PPSM_ACCESS_TOKEN_MINUTES` (default 60). Rotate `PPSM_SECRET_KEY` on incident — all tokens become invalid.

OIDC and SAML providers are pluggable via `PPSM_AUTH_PROVIDER`. The local provider is intended for development and break-glass only.

## Authorization

All privileged endpoints declare `Depends(require_roles(...))`. The frontend hides actions from users without the role, but the backend re-checks every request — UI checks alone are not relied upon.

The approval workflow rejects transitions if the caller lacks the role required by the *next* step. A user can never advance a request through multiple steps because each step enforces its own role.

## Data at rest

- PPSM data: PostgreSQL with disk encryption at the volume layer.
- Firewall credentials: AES-GCM, key from `PPSM_ENCRYPTION_KEY`, AAD bound to device id (rebinding a credential to a different device decrypts to garbage).

## Data in transit

- TLS 1.2+ only at ingress.
- Audit log records `source_ip` from the immediate `Request.client.host`. If you add an L7 proxy in front, configure `proxy_set_header X-Forwarded-For` and add a trusted-proxy middleware.

## Logging hygiene

Structured logs emit JSON to stdout. Sensitive fields are not formatted via repr; passwords and credentials never reach a log statement. Audit `before`/`after` payloads come from explicit `record(...)` calls — they never include hashed passwords or encrypted credentials.

## Threats considered

| Threat | Mitigation |
|---|---|
| Token theft | Short TTL; tokens revocable by deactivating the user (see test) |
| Authorization bypass via forged role claim | Roles read from DB on every request, never from JWT |
| Log tampering | Hash-chained `audit_events`; periodic `verify_chain` |
| Direct firewall modification | Apply gated by Firewall Implementer role + APPROVED_STATUSES |
| Credential leakage | Encrypted at rest; never logged; AAD bound to device id |
| Workbook upload as RCE vector | openpyxl read in `data_only` mode; macros not executed |
| Malformed Excel | `WorkbookParseError` -> 400 |
| `any-any` rule sneak | Validation flags as error, blocks submission |
| Drift-driven privilege escalation | Drift detection lists unauthorized rules; admin-only remediation |

## Reporting issues

Report security issues via your organization's vulnerability disclosure channel. Do not file as a public GitHub issue.
