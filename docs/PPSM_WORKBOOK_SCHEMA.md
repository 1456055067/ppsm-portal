# PPSM Workbook Schema (`PPSM.xlsm`)

The portal preserves bidirectional compatibility with the manual PPSM workbook. This document is the canonical reference for that workbook structure as understood by the importer and exporter.

> The actual `PPSM.xlsm` was not available in the build environment. The schema below is taken from the field list and structure documented in the project requirements and is treated as authoritative for the importer/exporter. If a real workbook is supplied later, run `python -m app.cli.inspect_workbook <path>` to regenerate this document and verify column ordering.

## Sheets

| Sheet | Purpose |
|---|---|
| `PPSM` | Main request data; contains the `PPSMList` table and header metadata block |
| `Glossary` | Definitions for boundaries, types, logical points, VPN tunnel types |
| `Instructions` | User-facing instructions (informational only) |

## Header / system metadata block (sheet `PPSM`, above table)

These cells appear above the `PPSMList` table and are read on import / written on export. The importer locates them by label, not by fixed cell address, so cosmetic re-layout is tolerated.

- Date Exported
- Exported By
- Office / Org
- Information System Owner
- POC Name
- POC Phone
- POC E-Mail
- System Name
- eMASS System ID
- DITPR ID
- System Version/Release Number
- Date Reviewed / Updated
- Reviewed / Updated By

## `PPSMList` table columns (in order)

| # | Column | Notes |
|---|---|---|
| 1 | # | Row sequence number, preserved on round-trip |
| 2 | Type | Validated against `PPSM Types` |
| 3 | Application/Software Record Name | free text |
| 4 | Protocol | TCP/UDP/ICMP/ESP/AH/other |
| 5 | Data Service | free text (e.g. HTTPS, SSH) |
| 6 | Port | int, range, list, or `any` |
| 7 | Boundary | validated against `Boundaries` |
| 8 | Source Device or Server Name | free text |
| 9 | Source Physical Location or Cloud Service Provider | free text |
| 10 | Source IP Address | IPv4/IPv6/CIDR/`any` |
| 11 | Source FQDN | optional |
| 12 | Connection Logical Source Point | validated against `Connection Logical Source Points` |
| 13 | Destination Device or Server Name | free text |
| 14 | Destination Physical Location or Cloud Service Provider | free text |
| 15 | Destination IP Address | IPv4/IPv6/CIDR/`any` |
| 16 | Destination FQDN | optional |
| 17 | Connection Logical Destination Point | validated against `Connection Logical Destination Points` |
| 18 | VPN / Encrypted Tunnel Traffic | yes/no |
| 19 | VPN Tunnel Type | required when col 18 = yes; validated against `VPN Tunnel Types` |
| 20 | Purpose | mission/business need (required) |

## Reference / validation lists

The `Glossary` sheet (and named ranges in the original workbook) define the allowed values for the validation columns. The portal seeds the same canonical sets from `seed/glossary.json`.

- **Boundaries:** Internal Enclave, DMZ, External (Internet), NIPRNet, SIPRNet, Cloud Tenant, Partner Network, Management Network
- **PPSM Types:** New, Modify, Recertify, Retire
- **Connection Logical Source Points:** Workstation, Server, Application Tier, Database Tier, Management Plane, Jump Host, Cloud VPC, External Service
- **Connection Logical Destination Points:** Workstation, Server, Application Tier, Database Tier, Management Plane, Jump Host, Cloud VPC, External Service
- **VPN / Encrypted Tunnel Traffic:** Yes, No
- **VPN Tunnel Types:** IPsec, TLS, SSH, WireGuard, MACsec, Other

## Round-trip rules (importer/exporter)

1. **Header labels are matched case-insensitively with whitespace collapsed.** Unknown labels are preserved as `extra_metadata` on the package and re-emitted on export under a `# Other Metadata` block.
2. **Row numbers are preserved.** Imported rows record their original row index in `flow_entry.import_row_no` for traceability. Re-exporting renumbers `#` from 1, but the original number is retained in audit metadata.
3. **Validation list values are matched case-insensitively.** Unknown values cause an import warning; the row is still imported in `draft` state with a `validation_results` row attached.
4. **Empty rows are skipped.**
5. **Export emits four sheets:** `PPSM`, `ValidationWarnings`, `ApprovalHistory`, `ImplementationHistory`. The original `Glossary` and `Instructions` sheets are emitted from the canonical seed so the resulting workbook stands alone.
