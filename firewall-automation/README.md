# Firewall Automation

Vendor-neutral adapters convert approved PPSM flows into firewall rules. The contract is in `backend/app/adapters/base.py` (`FirewallAdapter` Protocol).

| Adapter | Status | Notes |
|---|---|---|
| `mock` | Complete | In-memory; used for tests and dev demo |
| `palo_alto_panorama` | Skeleton | Read-only paths and diff render; apply guarded — see `docs/firewall/PANORAMA.md` |
| `cisco_asa` | Not started | Planned: ASA REST API or SSH/CLI |
| `cisco_fmc` | Not started | Planned: FMC REST API |
| `fortinet_fortimanager` | Not started | Planned: FortiManager JSON-RPC |
| `iptables_nftables` | Not started | Planned for lab use only |

## Adding a new adapter

1. Subclass `FirewallAdapter` in `backend/app/adapters/<vendor>.py`.
2. Implement: `validate_connection`, `fetch_current_rules`, `diff`, `apply`, `verify`, `rollback`.
3. Register in `backend/app/adapters/registry.py`.
4. Add a `DeviceVendor` enum value in `backend/app/models/firewall.py`.
5. Add tests under `backend/app/tests/` modeled on `test_mock_adapter.py`.

## Safety rules

- `apply(..., dry_run=True)` MUST NOT mutate the device.
- `rollback(plan)` must succeed offline (no further user input). The plan is captured at preview time.
- Adapters MUST refuse to apply if the rule set's `payload_signature` doesn't match the original.
- Never log credentials or full payloads at INFO; payloads include sensitive endpoint addresses.
