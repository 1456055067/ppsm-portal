"""PPSM workbook import/export. Round-trips the manual `PPSM.xlsm` template.

The structure documented in `docs/PPSM_WORKBOOK_SCHEMA.md` is the authority.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.models.ppsm import FlowEntry, PPSMRequest

# (excel column header) -> FlowEntry attribute
COLUMN_MAP: list[tuple[str, str]] = [
    ("#", "_row_no"),
    ("Type", "type"),
    ("Application/Software Record Name", "application_name"),
    ("Protocol", "protocol"),
    ("Data Service", "data_service"),
    ("Port", "port"),
    ("Boundary", "boundary"),
    ("Source Device or Server Name", "src_device"),
    ("Source Physical Location or Cloud Service Provider", "src_location"),
    ("Source IP Address", "src_ip"),
    ("Source FQDN", "src_fqdn"),
    ("Connection Logical Source Point", "src_logical_point"),
    ("Destination Device or Server Name", "dst_device"),
    ("Destination Physical Location or Cloud Service Provider", "dst_location"),
    ("Destination IP Address", "dst_ip"),
    ("Destination FQDN", "dst_fqdn"),
    ("Connection Logical Destination Point", "dst_logical_point"),
    ("VPN / Encrypted Tunnel Traffic", "vpn_encrypted"),
    ("VPN Tunnel Type", "vpn_tunnel_type"),
    ("Purpose", "purpose"),
]

HEADER_FIELDS: list[tuple[str, str]] = [
    ("Date Exported", "_date_exported"),
    ("Exported By", "_exported_by"),
    ("Office / Org", "office_org"),
    ("Information System Owner", "info_system_owner"),
    ("POC Name", "poc_name"),
    ("POC Phone", "poc_phone"),
    ("POC E-Mail", "poc_email"),
    ("System Name", "system_name"),
    ("eMASS System ID", "emass_system_id"),
    ("DITPR ID", "ditpr_id"),
    ("System Version/Release Number", "system_version"),
    ("Date Reviewed / Updated", "date_reviewed_updated"),
    ("Reviewed / Updated By", "reviewed_updated_by"),
]


def _norm(label: str) -> str:
    return re.sub(r"\s+", " ", label or "").strip().casefold()


@dataclass
class ImportResult:
    metadata: dict[str, Any]
    flows: list[dict[str, Any]]
    extra_metadata: dict[str, Any]
    warnings: list[str]


class WorkbookParseError(Exception):
    pass


def parse_workbook(data: bytes) -> ImportResult:
    try:
        wb = load_workbook(io.BytesIO(data), data_only=True, read_only=False)
    except Exception as e:  # noqa: BLE001
        raise WorkbookParseError(f"could not open workbook: {e}") from e

    if "PPSM" not in wb.sheetnames:
        raise WorkbookParseError("workbook missing required sheet 'PPSM'")
    ws = wb["PPSM"]

    # Read header metadata: scan for label/value pairs in adjacent cells.
    metadata: dict[str, Any] = {}
    extra_metadata: dict[str, Any] = {}
    warnings: list[str] = []

    expected_headers = {_norm(c[0]): c[0] for c in COLUMN_MAP}
    header_row_idx: int | None = None
    header_col_offset: int = 1

    # Find the header row of the PPSMList table.
    for row in ws.iter_rows(min_row=1, max_row=200, values_only=False):
        labels_in_row = [(_norm(str(c.value)) if c.value is not None else "") for c in row]
        match_count = sum(1 for x in labels_in_row if x in expected_headers)
        if match_count >= 5:
            header_row_idx = row[0].row
            for i, lbl in enumerate(labels_in_row):
                if lbl in expected_headers:
                    header_col_offset = i + 1
                    break
            break

    if header_row_idx is None:
        raise WorkbookParseError("could not locate PPSMList header row")

    # Read metadata block above the header row by scanning labels.
    label_to_attr = {_norm(lbl): attr for lbl, attr in HEADER_FIELDS}
    for r in ws.iter_rows(min_row=1, max_row=header_row_idx - 1, values_only=False):
        for i, cell in enumerate(r):
            if cell.value is None:
                continue
            key = _norm(str(cell.value))
            if key in label_to_attr:
                # value is the next non-empty cell in the row
                val = None
                for nxt in r[i + 1 :]:
                    if nxt.value is not None and str(nxt.value).strip() != "":
                        val = nxt.value
                        break
                metadata[label_to_attr[key]] = val
            elif cell.value and i + 1 < len(r) and r[i + 1].value is not None:
                # preserve unknown labels as extra metadata
                extra_metadata[str(cell.value).strip()] = r[i + 1].value

    # Build column ordering from the actual sheet header row.
    header_cells = [c.value for c in ws[header_row_idx]][header_col_offset - 1 :]
    column_attr_by_index: dict[int, str] = {}
    for i, hv in enumerate(header_cells):
        if hv is None:
            continue
        norm = _norm(str(hv))
        for lbl, attr in COLUMN_MAP:
            if _norm(lbl) == norm:
                column_attr_by_index[i] = attr
                break

    flows: list[dict[str, Any]] = []
    for row in ws.iter_rows(min_row=header_row_idx + 1, values_only=False):
        values = [c.value for c in row][header_col_offset - 1 :]
        if all(v is None or str(v).strip() == "" for v in values):
            continue
        row_dict: dict[str, Any] = {"_row_no": row[0].row}
        for idx, attr in column_attr_by_index.items():
            if idx < len(values):
                v = values[idx]
                if isinstance(v, datetime | date):
                    v = v.isoformat()
                if attr == "_row_no" and isinstance(v, int | float):
                    row_dict["_row_no"] = int(v)
                elif attr.startswith("_"):
                    continue
                else:
                    row_dict[attr] = (None if v is None else str(v).strip()) or None
        flows.append(row_dict)

    return ImportResult(
        metadata=metadata, flows=flows, extra_metadata=extra_metadata, warnings=warnings
    )


def export_workbook(
    request: PPSMRequest,
    flows: list[FlowEntry],
    *,
    exported_by: str,
    validation_warnings: list[dict] | None = None,
    approval_history: list[dict] | None = None,
    implementation_history: list[dict] | None = None,
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "PPSM"

    bold = Font(bold=True)
    header_fill = PatternFill("solid", fgColor="DDEBF7")

    # Metadata block
    metadata_values = [
        ("Date Exported", datetime.utcnow().date().isoformat()),
        ("Exported By", exported_by),
        ("Office / Org", request.office_org),
        ("Information System Owner", request.info_system_owner),
        ("POC Name", request.poc_name),
        ("POC Phone", request.poc_phone),
        ("POC E-Mail", request.poc_email),
        ("System Name", request.system_name),
        ("eMASS System ID", request.emass_system_id),
        ("DITPR ID", request.ditpr_id),
        ("System Version/Release Number", request.system_version),
        (
            "Date Reviewed / Updated",
            request.date_reviewed_updated.isoformat() if request.date_reviewed_updated else None,
        ),
        ("Reviewed / Updated By", request.reviewed_updated_by),
    ]
    for i, (label, value) in enumerate(metadata_values, start=1):
        ws.cell(row=i, column=1, value=label).font = bold
        ws.cell(row=i, column=2, value=value)

    table_start = len(metadata_values) + 2
    headers = [c[0] for c in COLUMN_MAP]
    for col, label in enumerate(headers, start=1):
        c = ws.cell(row=table_start, column=col, value=label)
        c.font = bold
        c.fill = header_fill
        c.alignment = Alignment(wrap_text=True, vertical="center")

    for ridx, flow in enumerate(flows, start=1):
        for col, (_, attr) in enumerate(COLUMN_MAP, start=1):
            if attr == "_row_no":
                value = ridx
            else:
                value = getattr(flow, attr, None)
            ws.cell(row=table_start + ridx, column=col, value=value)

    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 24

    # Validation warnings
    vw = wb.create_sheet("ValidationWarnings")
    vw.append(["Severity", "Code", "Field", "Flow ID", "Message"])
    for row in validation_warnings or []:
        vw.append([row.get("severity"), row.get("code"), row.get("field"), row.get("flow_id"), row.get("message")])

    # Approval history
    ah = wb.create_sheet("ApprovalHistory")
    ah.append(["When", "Actor", "Role", "Decision", "From", "To", "Comments"])
    for row in approval_history or []:
        ah.append(
            [
                row.get("when"),
                row.get("actor"),
                row.get("role"),
                row.get("decision"),
                row.get("previous_status"),
                row.get("new_status"),
                row.get("comments"),
            ]
        )

    # Implementation history
    ih = wb.create_sheet("ImplementationHistory")
    ih.append(["When", "Phase", "Success", "Change Request", "Output", "Error"])
    for row in implementation_history or []:
        ih.append(
            [
                row.get("when"),
                row.get("phase"),
                row.get("success"),
                row.get("change_request_id"),
                str(row.get("output") or ""),
                row.get("error"),
            ]
        )

    # Glossary mirror so the workbook stands alone
    gl = wb.create_sheet("Glossary")
    from app.services.glossary import glossary as _gl

    g = _gl()
    gl.append(["Category", "Value"])
    for category, values in g.items():
        for v in values:
            gl.append([category, v])

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
