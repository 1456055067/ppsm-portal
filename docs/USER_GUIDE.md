# User Guide

## Sign in

After `make up && make seed`, browse to http://localhost:5173 and sign in with one of the demo accounts:

| Email | Role | What they can do |
|---|---|---|
| `requester@example.mil` | Requester | Create draft requests, add flows, import workbooks, submit |
| `owner@example.mil` | System Owner | Create systems and packages, edit any draft |
| `sec@example.mil` | Security Reviewer | Approve at the security review step |
| `net@example.mil` | Network Reviewer | Approve at the network review step; manage devices |
| `issm@example.mil` | ISSM | Approve at the ISSM step |
| `ao@example.mil` | AO/AODR | Final approval |
| `fw@example.mil` | Firewall Implementer | Generate previews and apply changes |
| `audit@example.mil` | Auditor | Read audit log, run chain verification |
| `admin@example.mil` | Admin | Full access |

The demo password is `Passw0rd!`. **Change it before any non-demo use.**

## Submit a PPSM request

1. Sign in as `requester@example.mil`.
2. Go to **PPSM Requests → New request**, pick a package, give it a title and a system name.
3. On the request detail page, click **Add flow** and fill in protocol, port, source/destination, purpose, etc.
4. Click **Validate** to see issue list and overall risk.
5. Click **Submit**. The request enters the approval workflow.

## Import a PPSM workbook

1. Go to **Import Workbook**.
2. Select an ATO package and upload your `PPSM.xlsm`.
3. The portal parses the metadata block above the table and the `PPSMList` rows.
4. Imported rows are validated. Errors and warnings are shown after import.
5. The imported request lands in **draft** so the requester can fix problems before submitting.

## Approval workflow

```
Draft -> Submitted -> Security Review -> Network Review -> ISSM Review
      -> AO/AODR -> Approved for Implementation -> Implementation Pending
      -> Implemented -> Validation Pending -> Validated
```

At each step, only the user with the required role can advance the state. Reject or return-for-rework is also available.

## Firewall implementation

1. Sign in as `fw@example.mil` and open **Firewall Implementation**.
2. Pick an approved request and a device, then click **Generate preview**.
3. Review the diff. Save it for the change-window approval pack.
4. Click **Dry-run apply** to confirm with the adapter without writing anything.
5. During the change window, click **Apply now**. Verification runs immediately and the request moves to "Implemented".

Rules can be rolled back from the change request via the API (`POST /api/v1/firewall/rollback`); a UI rollback button is reserved for the next iteration.

## Export

From a request detail page, click **Export .xlsx**. The download contains:
- `PPSM` sheet (header metadata + PPSMList table) matching the manual template
- `ValidationWarnings` sheet
- `ApprovalHistory` sheet
- `ImplementationHistory` sheet
- `Glossary` sheet (canonical reference values)
