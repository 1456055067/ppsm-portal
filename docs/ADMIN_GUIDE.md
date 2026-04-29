# Administrator Guide

## Initial setup

```bash
make up        # starts postgres, redis, backend, frontend, mock firewall
make seed      # demo users/system/package/device
```

The backend runs Alembic migrations on startup. To run migrations manually:

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend alembic revision -m "describe change"  # then edit
```

## Configuration

All configuration is by environment variable. Required for production:

| Variable | Purpose |
|---|---|
| `PPSM_DATABASE_URL` | SQLAlchemy URL (PostgreSQL) |
| `PPSM_SECRET_KEY` | JWT signing key (>=32 bytes) |
| `PPSM_ENCRYPTION_KEY` | At-rest encryption key for firewall credentials (>=32 bytes) |
| `PPSM_AUTH_PROVIDER` | `local` (default), `oidc`, or `saml` |
| `PPSM_OIDC_ISSUER` / `PPSM_OIDC_CLIENT_ID` / `PPSM_OIDC_CLIENT_SECRET` | OIDC config when provider=oidc |
| `PPSM_CORS_ORIGINS` | JSON list of permitted browser origins |

Pull these from your secret store (Vault, AWS Secrets Manager, SealedSecrets) — never bake into images.

## Roles

Roles are stored on the user record (`users.roles`). Add an admin user via SQL once for a first deployment:

```sql
INSERT INTO users (id, email, full_name, hashed_password, is_active, roles)
VALUES ('00000000-0000-0000-0000-000000000001', 'me@example.mil', 'Me',
        'bcrypt-hash-here', true, '["admin"]');
```

After that, manage users from the **Admin** UI page.

## Adding a firewall device

1. Sign in as Admin or Network Reviewer.
2. **Firewall Devices → Add firewall device**.
3. Enter name, vendor, hostname, API key.
4. Click **Test** to validate connectivity. The credential is decrypted only inside the adapter call.

For Palo Alto Panorama, the API key must be obtained out-of-band and rotated per `IA-5(1)`. The Panorama adapter is a skeleton — see `docs/firewall/PANORAMA.md` (forthcoming) before enabling apply.

## Backups

```
0 2 * * * pg_dump $PPSM_DATABASE_URL | gzip > /backup/ppsm-$(date +\%F).sql.gz
0 3 * * * /usr/local/bin/audit-export.sh    # exports audit_events to WORM bucket
```

To restore:

```
gunzip -c ppsm-YYYY-MM-DD.sql.gz | psql $PPSM_DATABASE_URL
```

After a partial restore, run `POST /api/v1/audit/verify` and document any chain break in your SI-4 incident log.

## Monitoring

- `/healthz` — process up
- `/readyz` — readiness for traffic
- `/metrics` — Prometheus (added in next iteration; planned exposed via uvicorn workers)
- Structured JSON logs go to stdout — ship via your collector of choice (fluentbit, vector).
