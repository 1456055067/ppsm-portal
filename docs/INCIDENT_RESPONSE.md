# Incident Response Considerations

## What an incident looks like

- `POST /api/v1/audit/verify` returns `ok=false`
- Drift report shows unauthorized rules
- A user reports that a request appeared in their queue without prior approval at the previous step
- Multiple failed login events for the same email in audit log
- Firewall apply failed verification

## Immediate actions

1. **Capture state.** Take a `pg_dump` of the database. Do NOT mutate.
2. **Snapshot affected device configs.** Pull running config out-of-band.
3. **Page the AO and ISSM.**
4. **Suspend automation.** Disable Firewall Implementer accounts (`UPDATE users SET is_active=false WHERE 'firewall_implementer' = ANY(roles)`).
5. **Cordon the cluster** if exploitation is suspected; new pods cannot be scheduled but live traffic continues.

## Investigate

- Compare DB snapshot to last known-good audit archive (WORM bucket).
- Re-run `verify_chain`. The first broken `seq` indicates the earliest tampered or missing record.
- Pull logs around that time (`kubectl logs -l app=ppsm-backend --since=...`).
- For drift: `GET /api/v1/firewall/devices/{id}/drift` and cross-reference with rule_set payloads.

## Recover

- For audit corruption: restore DB from last good backup, re-import audit archive. Document the gap in incident report.
- For unauthorized firewall rules: rollback via stored plan, then re-apply only after a fresh PPSM approval cycle.
- Rotate `PPSM_SECRET_KEY` (invalidates all bearer tokens).
- Rotate `PPSM_ENCRYPTION_KEY` (re-encrypt firewall credentials via rotation script).

## Post-incident

- 5-Whys document.
- AC-2 review: did account provisioning gaps contribute?
- CM-3 review: was the change control bypassed?
- Update this runbook based on what was missing.
