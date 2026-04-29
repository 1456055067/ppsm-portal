# Backup & Restore

## What to back up

1. **PostgreSQL** — all PPSM Portal state. `pg_dump --format=custom`.
2. **Audit archives** — `audit_events` exported daily to WORM storage. The hash chain lets you detect tampering after restore.
3. **Secrets** — managed in your secret store (Vault, AWS Secrets Manager). Not on disk.

## Schedule (suggested)

- Hourly: WAL archiving (PostgreSQL streaming replica)
- Daily 02:00: full pg_dump, GPG-encrypt, ship to backup bucket
- Daily 03:00: audit-only export (`COPY (SELECT * FROM audit_events ORDER BY seq) TO STDOUT`) to WORM bucket
- Weekly: restore drill in a sandbox cluster

## Restore steps

```bash
# 1. Restore database
gunzip -c ppsm-2026-04-25.sql.gz | pg_restore -d $PPSM_DATABASE_URL --clean --if-exists

# 2. Restart backend (will reapply migrations if needed)
kubectl rollout restart deployment/ppsm-backend -n ppsm-portal

# 3. Verify audit chain
curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" https://ppsm/api/v1/audit/verify
# {"ok": true, "last_seq_verified": 12345}
```

If `ok` is false, document the chain break in your SI-4 incident log and reconcile against the WORM audit archive.

## Crypto-key rotation

Encryption is keyed by `PPSM_ENCRYPTION_KEY`. Rotation procedure:

1. Issue new key in secret store (do not remove old yet).
2. Run `python -m app.cli.rotate_credentials --old-key=$OLD --new-key=$NEW`.
3. Verify with `firewall.devices/{id}/test`.
4. Remove old key from secret store.
