# Architecture

## System diagram (text)

```
                +-------------------+
                |   Browser (SPA)   |
                +---------+---------+
                          | HTTPS (TLS, SC-8)
                          v
                +---------+---------+
                |   Ingress (nginx) |
                +---------+---------+
                          |
                          v
        +-----------------+------------------+
        |          FastAPI Backend           |
        |  AuthZ (deps.py)                   |
        |  PPSM workflow / validation / risk |
        |  Excel I/O                         |
        |  Firewall adapter dispatcher       |
        |  Audit chain                       |
        +-+------------+----------+----------+
          |            |          |
          v            v          v
+--------+--+   +------+----+   +-+--------------------+
| Postgres  |   |  Redis    |   | Firewall Adapters    |
| (RMF DB)  |   | (cache)   |   | mock | panorama |...|
+-----------+   +-----------+   +----------------------+
                                          |
                                          v
                                +--------------------+
                                | Firewall devices   |
                                | (out-of-band mgmt) |
                                +--------------------+
```

## PPSM workflow

```
draft -> submitted -> security_review -> network_review -> issm_review
      -> ao_approval -> approved_for_implementation
      -> implementation_pending -> implemented -> validation_pending -> validated

Any step can return_for_rework or reject; rejected and validated are terminal.
```

## Firewall change flow

```
approved request + device --[generate]--> RuleSet (signed payload)
                              |
                              v
                          adapter.diff()  -> proposed change
                              |
                              v
              +-- preview (read-only) --> change_request (PREVIEW_READY)
              |
              +-- dry-run apply        --> ImplementationResult(phase=dry_run)
              |
              +-- approved + window    --> apply -> verify -> APPLIED/VERIFIED
              |
              +-- failure              --> rollback (snapshot) -> ROLLED_BACK
```

## Data flow

User input -> Pydantic schema validation -> SQLAlchemy session -> Postgres
                                          \-> ValidationResult rows
                                          \-> AuditEvent (hash-chained)
Approved PPSM -> firewall.materialize_rule_set -> RuleSet/Rule rows
RuleSet -> adapter -> live device
Live device -> drift detection -> drift report
