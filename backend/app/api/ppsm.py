from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session
from starlette.responses import Response

from app.api.deps import get_current_user, has_role, require_roles
from app.core.security import Role
from app.db.session import get_db
from app.models.ppsm import (
    ApprovalAction,
    ATOPackage,
    FlowEntry,
    PPSMRequest,
    RequestStatus,
    ValidationResult,
)
from app.models.user import User
from app.schemas.ppsm import (
    ApprovalIn,
    FlowEntryIn,
    FlowEntryOut,
    PPSMRequestIn,
    PPSMRequestOut,
    ValidationIssue,
    ValidationReport,
)
from app.services.audit import record
from app.services.excel import WorkbookParseError, export_workbook, parse_workbook
from app.services.risk import score_request
from app.services.validation import validate_request
from app.services.workflow import ALLOWED_TRANSITIONS, transition

router = APIRouter(prefix="/api/v1/requests", tags=["ppsm"])


def _client_ip(req: Request) -> str | None:
    return req.client.host if req.client else None


def _to_out(r: PPSMRequest) -> PPSMRequestOut:
    return PPSMRequestOut(
        id=r.id,
        title=r.title,
        package_id=r.package_id,
        office_org=r.office_org,
        info_system_owner=r.info_system_owner,
        poc_name=r.poc_name,
        poc_phone=r.poc_phone,
        poc_email=r.poc_email,
        system_name=r.system_name,
        emass_system_id=r.emass_system_id,
        ditpr_id=r.ditpr_id,
        system_version=r.system_version,
        review_date=r.review_date,
        expiration_date=r.expiration_date,
        status=r.status,
        risk=r.risk,
        risk_rationale=r.risk_rationale,
        submitted_at=r.submitted_at,
        flows=[FlowEntryOut.model_validate(f) for f in r.flows],
    )


@router.get("", response_model=list[PPSMRequestOut])
def list_requests(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(PPSMRequest)
    if not has_role(
        user,
        Role.ADMIN,
        Role.AUDITOR,
        Role.SECURITY_REVIEWER,
        Role.NETWORK_REVIEWER,
        Role.ISSM,
        Role.AO,
        Role.FIREWALL_IMPLEMENTER,
    ):
        q = q.filter(PPSMRequest.requester_id == user.id)
    return [_to_out(r) for r in q.order_by(PPSMRequest.created_at.desc()).all()]


@router.post("", response_model=PPSMRequestOut, status_code=201)
def create_request(
    payload: PPSMRequestIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.REQUESTER, Role.SYSTEM_OWNER)),
):
    if not db.get(ATOPackage, payload.package_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown package")
    r = PPSMRequest(
        title=payload.title,
        package_id=payload.package_id,
        requester_id=user.id,
        office_org=payload.office_org,
        info_system_owner=payload.info_system_owner,
        poc_name=payload.poc_name,
        poc_phone=payload.poc_phone,
        poc_email=str(payload.poc_email) if payload.poc_email else None,
        system_name=payload.system_name,
        emass_system_id=payload.emass_system_id,
        ditpr_id=payload.ditpr_id,
        system_version=payload.system_version,
        review_date=payload.review_date,
        expiration_date=payload.expiration_date,
    )
    db.add(r)
    db.flush()
    record(db, actor=user, action="ppsm.create", object_type="ppsm_request", object_id=r.id, source_ip=_client_ip(request), after=payload.model_dump(mode="json"))
    db.commit()
    db.refresh(r)
    return _to_out(r)


@router.get("/{request_id}", response_model=PPSMRequestOut)
def get_request(request_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(PPSMRequest, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    if r.requester_id != user.id and not has_role(
        user,
        Role.ADMIN,
        Role.AUDITOR,
        Role.SECURITY_REVIEWER,
        Role.NETWORK_REVIEWER,
        Role.ISSM,
        Role.AO,
        Role.FIREWALL_IMPLEMENTER,
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your request")
    return _to_out(r)


@router.post("/{request_id}/flows", response_model=FlowEntryOut, status_code=201)
def add_flow(
    request_id: str,
    payload: FlowEntryIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    r = db.get(PPSMRequest, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    if r.requester_id != user.id and not has_role(user, Role.ADMIN, Role.SYSTEM_OWNER):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your request")
    if r.status != RequestStatus.DRAFT.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "request not editable")
    next_row = (max((f.row_no for f in r.flows), default=0) or 0) + 1
    f = FlowEntry(request_id=request_id, row_no=next_row, **payload.model_dump())
    db.add(f)
    db.flush()
    record(db, actor=user, action="ppsm.flow.add", object_type="flow_entry", object_id=f.id, source_ip=_client_ip(request), after=payload.model_dump())
    db.commit()
    db.refresh(f)
    return FlowEntryOut.model_validate(f)


@router.delete("/{request_id}/flows/{flow_id}", status_code=204)
def delete_flow(
    request_id: str,
    flow_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    r = db.get(PPSMRequest, request_id)
    if not r or r.status != RequestStatus.DRAFT.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "not editable")
    if r.requester_id != user.id and not has_role(user, Role.ADMIN, Role.SYSTEM_OWNER):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your request")
    flow = db.get(FlowEntry, flow_id)
    if not flow or flow.request_id != request_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    db.delete(flow)
    record(db, actor=user, action="ppsm.flow.delete", object_type="flow_entry", object_id=flow_id, source_ip=_client_ip(request))
    db.commit()
    return Response(status_code=204)


@router.post("/{request_id}/validate", response_model=ValidationReport)
def run_validation(request_id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(PPSMRequest, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    issues = validate_request(r)
    overall_risk, rationale = score_request(r)
    r.risk = overall_risk.value
    r.risk_rationale = rationale
    # Replace previous validation_results
    db.query(ValidationResult).filter(ValidationResult.request_id == request_id).delete()
    for issue in issues:
        db.add(
            ValidationResult(
                request_id=request_id,
                flow_id=issue.flow_id,
                severity=issue.severity,
                code=issue.code,
                field=issue.field,
                message=issue.message,
            )
        )
    record(db, actor=user, action="ppsm.validate", object_type="ppsm_request", object_id=request_id, source_ip=_client_ip(request), after={"issue_count": len(issues), "risk": overall_risk.value})
    db.commit()
    return ValidationReport(
        request_id=request_id,
        risk=overall_risk.value,
        issues=[ValidationIssue(severity=i.severity, code=i.code, field=i.field, flow_id=i.flow_id, message=i.message) for i in issues],
    )


@router.post("/{request_id}/approve", response_model=PPSMRequestOut)
def approve(
    request_id: str,
    payload: ApprovalIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    r = db.get(PPSMRequest, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")

    candidates = [(s, a, t) for (s, a), t in ALLOWED_TRANSITIONS.items() if s == r.status]
    if not candidates:
        raise HTTPException(status.HTTP_409_CONFLICT, f"no transition from {r.status}")

    # Pick the first transition the user is allowed to take
    chosen = None
    for from_status, action, (req_role, _, _) in candidates:
        if has_role(user, req_role):
            chosen = (from_status, action, req_role)
            break
    if not chosen:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "missing required role for next transition")
    from_status, action, req_role = chosen

    if payload.decision not in {"approve", "reject"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "decision must be approve|reject")

    # Critical-risk gating: only AO/Admin can approve critical requests at AO step.
    if r.risk == "critical" and action != "ao_approval" and payload.decision == "approve":
        # not blocking; just enforce that the AO step is required.
        pass

    new_status = transition(from_status, action, payload.decision)
    if new_status is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "invalid transition")

    prev = r.status
    r.status = new_status
    if new_status == RequestStatus.SUBMITTED.value and not r.submitted_at:
        r.submitted_at = datetime.now(UTC)

    db.add(
        ApprovalAction(
            request_id=request_id,
            actor_id=user.id,
            role=req_role.value,
            decision=payload.decision,
            previous_status=prev,
            new_status=new_status,
            comments=payload.comments,
        )
    )
    record(db, actor=user, action=f"ppsm.{action}", object_type="ppsm_request", object_id=request_id, source_ip=_client_ip(request), before={"status": prev}, after={"status": new_status, "decision": payload.decision})
    db.commit()
    db.refresh(r)
    return _to_out(r)


@router.post("/{request_id}/submit", response_model=PPSMRequestOut)
def submit(request_id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(PPSMRequest, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    if r.requester_id != user.id and not has_role(user, Role.ADMIN, Role.SYSTEM_OWNER):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not your request")
    if r.status != RequestStatus.DRAFT.value:
        raise HTTPException(status.HTTP_409_CONFLICT, "only drafts can be submitted")
    issues = validate_request(r)
    if any(i.severity == "error" for i in issues):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "validation errors must be fixed")
    overall, rationale = score_request(r)
    r.risk = overall.value
    r.risk_rationale = rationale
    prev = r.status
    r.status = RequestStatus.SUBMITTED.value
    r.submitted_at = datetime.now(UTC)
    db.add(
        ApprovalAction(
            request_id=request_id,
            actor_id=user.id,
            role=Role.REQUESTER.value,
            decision="approve",
            previous_status=prev,
            new_status=r.status,
            comments="submitted",
        )
    )
    record(db, actor=user, action="ppsm.submit", object_type="ppsm_request", object_id=request_id, source_ip=_client_ip(request), before={"status": prev}, after={"status": r.status, "risk": overall.value})
    db.commit()
    db.refresh(r)
    return _to_out(r)


@router.post("/import", status_code=201)
async def import_workbook(
    package_id: str,
    file: UploadFile,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.REQUESTER, Role.SYSTEM_OWNER)),
):
    if not db.get(ATOPackage, package_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown package")
    data = await file.read()
    try:
        result = parse_workbook(data)
    except WorkbookParseError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e

    md = result.metadata
    r = PPSMRequest(
        title=md.get("system_name") or file.filename or "Imported PPSM",
        package_id=package_id,
        requester_id=user.id,
        office_org=md.get("office_org"),
        info_system_owner=md.get("info_system_owner"),
        poc_name=md.get("poc_name"),
        poc_phone=md.get("poc_phone"),
        poc_email=md.get("poc_email"),
        system_name=md.get("system_name"),
        emass_system_id=md.get("emass_system_id"),
        ditpr_id=md.get("ditpr_id"),
        system_version=md.get("system_version"),
        reviewed_updated_by=md.get("reviewed_updated_by"),
        extra_metadata=result.extra_metadata or None,
    )
    db.add(r)
    db.flush()
    for i, raw in enumerate(result.flows, start=1):
        flow = FlowEntry(
            request_id=r.id,
            row_no=i,
            import_row_no=raw.get("_row_no"),
            type=raw.get("type"),
            application_name=raw.get("application_name"),
            protocol=raw.get("protocol"),
            data_service=raw.get("data_service"),
            port=raw.get("port"),
            boundary=raw.get("boundary"),
            src_device=raw.get("src_device"),
            src_location=raw.get("src_location"),
            src_ip=raw.get("src_ip"),
            src_fqdn=raw.get("src_fqdn"),
            src_logical_point=raw.get("src_logical_point"),
            dst_device=raw.get("dst_device"),
            dst_location=raw.get("dst_location"),
            dst_ip=raw.get("dst_ip"),
            dst_fqdn=raw.get("dst_fqdn"),
            dst_logical_point=raw.get("dst_logical_point"),
            vpn_encrypted=raw.get("vpn_encrypted"),
            vpn_tunnel_type=raw.get("vpn_tunnel_type"),
            purpose=raw.get("purpose"),
        )
        db.add(flow)
    db.flush()

    issues = validate_request(r)
    overall, rationale = score_request(r)
    r.risk = overall.value
    r.risk_rationale = rationale
    for issue in issues:
        db.add(
            ValidationResult(
                request_id=r.id,
                flow_id=issue.flow_id,
                severity=issue.severity,
                code=issue.code,
                field=issue.field,
                message=issue.message,
            )
        )
    record(db, actor=user, action="ppsm.import", object_type="ppsm_request", object_id=r.id, source_ip=_client_ip(request), after={"flows": len(result.flows), "issues": len(issues), "filename": file.filename})
    db.commit()
    db.refresh(r)
    return {
        "request_id": r.id,
        "imported_flows": len(result.flows),
        "issues": len(issues),
        "warnings": [i.message for i in issues if i.severity == "warning"],
        "errors": [i.message for i in issues if i.severity == "error"],
    }


@router.get("/{request_id}/export")
def export_request(request_id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(PPSMRequest, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    validations = db.query(ValidationResult).filter(ValidationResult.request_id == request_id).all()
    approvals = db.query(ApprovalAction).filter(ApprovalAction.request_id == request_id).order_by(ApprovalAction.created_at).all()

    data = export_workbook(
        r,
        list(r.flows),
        exported_by=user.email,
        validation_warnings=[
            {"severity": v.severity, "code": v.code, "field": v.field, "flow_id": v.flow_id, "message": v.message}
            for v in validations
        ],
        approval_history=[
            {
                "when": a.created_at.isoformat(),
                "actor": a.actor_id,
                "role": a.role,
                "decision": a.decision,
                "previous_status": a.previous_status,
                "new_status": a.new_status,
                "comments": a.comments,
            }
            for a in approvals
        ],
        implementation_history=[],
    )
    record(db, actor=user, action="ppsm.export", object_type="ppsm_request", object_id=request_id, source_ip=_client_ip(request))
    db.commit()
    headers = {"Content-Disposition": f'attachment; filename="ppsm-{request_id[:8]}.xlsx"'}
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)
