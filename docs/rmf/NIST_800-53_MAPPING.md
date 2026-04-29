# NIST SP 800-53 Rev. 5 Control Mapping

Mapping of relevant controls to PPSM Portal implementation. References point to source files; controls flagged as *partial* call out remaining work in `docs/rmf/CONTROL_GAPS.md`.

| Control | Title | Implementation | Where |
|---|---|---|---|
| AC-2 | Account Management | Active flag, hashed-password login, role assignment | `app/models/user.py`, `app/api/auth.py` |
| AC-3 | Access Enforcement | Server-side role checks on every privileged endpoint | `app/api/deps.py` (`require_roles`) |
| AC-5 | Separation of Duties | Approval workflow forbids same role advancing multiple steps | `app/services/workflow.py`, `app/api/ppsm.py` |
| AC-6 | Least Privilege | Role-based dependencies; admin override is the only bypass | `app/api/deps.py` |
| AU-2 | Auditable Events | Every privileged action records an audit event | `app/services/audit.py` (called from each router) |
| AU-3 | Content of Audit Records | actor, action, object, result, source IP, before/after | `app/models/audit.py` |
| AU-6 | Audit Review | `/api/v1/audit` and Audit page in UI | `app/api/audit.py`, `frontend/src/pages/Audit.tsx` |
| AU-8 | Time Stamps | UTC timestamps with timezone in DB | `app/models/_common.py` |
| AU-9 | Protection of Audit Information | Append-only contract, hash chain, periodic verification | `app/services/audit.py`, `verify_chain` |
| CA-7 | Continuous Monitoring | Drift detection between approved PPSM and live device state | `app/services/drift.py`, `/api/v1/firewall/devices/{id}/drift` |
| CM-2 | Baseline Configuration | Approved PPSM is the baseline; export reproduces it | `app/services/excel.py`, `app/services/firewall.py` |
| CM-3 | Configuration Change Control | All firewall changes require an approved PPSM request | `app/services/firewall.py` (`APPROVED_STATUSES` gate) |
| CM-5 | Access Restrictions for Change | Apply requires Firewall Implementer role | `app/api/firewall.py` (`require_roles`) |
| CM-6 | Configuration Settings | Configuration via env vars and Helm values; baselined in repo | `app/core/config.py`, `infrastructure/helm/values.yaml` |
| IA-2 | Identification and Authentication | Bearer JWT with iss/aud/exp; OIDC pluggable | `app/core/security.py`, `app/api/auth.py` |
| IA-5 | Authenticator Management | Bcrypt password hashing; tokens expire | `app/core/security.py` |
| SC-7 | Boundary Protection | Boundary modeled per flow; cross-boundary traffic raises risk | `app/services/risk.py`, `app/services/validation.py` |
| SC-8 | Transmission Confidentiality | TLS-only deployment; ingress redirects HTTP→HTTPS | `infrastructure/k8s/ingress.yaml` |
| SC-12 | Cryptographic Key Establishment | Encryption key sourced from secret store; AES-GCM | `app/core/crypto.py` |
| SC-13 | Cryptographic Protection | AES-GCM via `cryptography` library | `app/core/crypto.py` |
| SI-2 | Flaw Remediation | Dependency scanning hooks (pip-audit, trivy) in CI (template `docs/CI.md`) | `docs/CI.md` (forthcoming) |
| SI-4 | System Monitoring | Audit chain verification, drift detection, structured logs | `app/services/audit.py`, `app/services/drift.py` |
| SI-10 | Information Input Validation | Pydantic schemas + validation service for all input | `app/schemas/`, `app/services/validation.py` |

## Inheritance / shared responsibility

The portal expects the following from the hosting environment:

- **AC-7 (Unsuccessful Logon Attempts):** rate limiting at the WAF/ingress.
- **AU-9 / AU-11:** WORM storage for audit log archives.
- **SC-12:** KMS-backed key delivery via env injection.
- **SC-28:** disk encryption at the cluster volume layer.
