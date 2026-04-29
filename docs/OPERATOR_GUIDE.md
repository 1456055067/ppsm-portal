# Operator Guide

## One-command local startup

```bash
make up && make seed
```

This brings up Postgres, Redis, the backend (with migrations), the frontend, and the mock firewall service.

## Service topology

| Service | URL | Purpose |
|---|---|---|
| Frontend | http://localhost:5173 | React SPA |
| Backend | http://localhost:8000 | FastAPI |
| OpenAPI | http://localhost:8000/docs | Auto-generated Swagger UI |
| Postgres | localhost:5432 | PPSM database |
| Redis | localhost:6379 | (reserved for cache/rate-limit) |
| Mock firewall | http://localhost:9000 | Demo target |

## Common tasks

### Run all tests
```bash
cd backend && python -m pytest -q
cd ../security-tests && python -m pytest -q
cd ../frontend && npm test
```

### Inspect a request via API
```bash
TOKEN=$(curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"email":"requester@example.mil","password":"Passw0rd!"}' \
  http://localhost:8000/api/v1/auth/login | jq -r .access_token)

curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/requests
```

### Verify audit chain
```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/audit/verify
```

### Generate a firewall preview (after a request reaches APPROVED_FOR_IMPLEMENTATION)
```bash
curl -X POST -H "Authorization: Bearer $FW_TOKEN" -H 'Content-Type: application/json' \
  -d '{"request_id":"...","device_id":"..."}' \
  http://localhost:8000/api/v1/firewall/preview
```

### Tail logs
```bash
docker compose logs -f backend
docker compose logs -f frontend
```

## Production checklist (high level)

- [ ] Replace `PPSM_SECRET_KEY` and `PPSM_ENCRYPTION_KEY` with strong values from secret store
- [ ] Configure `PPSM_AUTH_PROVIDER=oidc` and provide IdP details
- [ ] Replace local seeded users with first admin via SQL, then onboard real users via OIDC
- [ ] Configure `PPSM_CORS_ORIGINS` to your real hostname
- [ ] Front the backend with TLS-terminating ingress (see `infrastructure/k8s/ingress.yaml`)
- [ ] Provision PostgreSQL with backup schedule and replica
- [ ] Wire audit archive job to WORM bucket
- [ ] Provision firewall service accounts; store keys in secret store; add devices in UI
- [ ] Run `pip-audit` and `trivy image` in CI; fail builds on high CVEs
- [ ] Enable rate-limiting at ingress (auth/login)
- [ ] Run `POST /api/v1/audit/verify` from a periodic job; alert on failure
