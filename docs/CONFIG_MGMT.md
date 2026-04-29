# Configuration Management Plan

CM-2/CM-6 baseline:

- **Source of truth:** the git branch `claude/ppsm-firewall-portal-89hyk` (and successors); change goes through PR review.
- **Build artifacts:** containers tagged `ppsm/backend:<git-sha>` and `ppsm/frontend:<git-sha>`. Helm chart pinned to a specific tag per environment.
- **Runtime config:** `infrastructure/helm/values.yaml` per env, sealed secrets for credentials. No prod config in the repo.
- **Schema migrations:** Alembic; one migration = one PR. Never edit a previously-shipped migration.
- **Reference data:** `seed/glossary.json` is part of the baseline. Changes require an ADR if the meaning of an existing value changes.

CM-3 process:

1. Engineer opens PR with the change and a short risk note.
2. CI runs `pytest`, `npm test`, `pip-audit`, `trivy image`.
3. Two reviewers; at least one with prod access.
4. Merge to main; CD pipeline tags artifacts and deploys to staging.
5. Promotion to prod requires a separate, identifiable approval.
6. Rollback playbook in `docs/BACKUP_RESTORE.md`.

CM-5 access restrictions:

- Cluster admin -> ops team only
- Production database write -> emergency break-glass account, audited
- PPSM Portal admin role -> no more than two staff members per environment
