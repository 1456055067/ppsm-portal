from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.adapters.base import RuleSpec
from app.adapters.registry import get_adapter
from app.api.deps import get_current_user, has_role, require_roles
from app.core.crypto import encrypt
from app.core.security import Role
from app.db.session import get_db
from app.models.firewall import (
    ChangeStatus,
    FirewallChangeRequest,
    FirewallDevice,
    FirewallRuleSet,
    ImplementationResult,
)
from app.models.ppsm import PPSMRequest, RequestStatus
from app.models.user import User
from app.schemas.firewall import (
    ApplyIn,
    DeviceIn,
    DeviceOut,
    FirewallRuleOut,
    GenerateRulesIn,
    PreviewOut,
)
from app.services.audit import record
from app.services.drift import detect_drift
from app.services.firewall import APPROVED_STATUSES, materialize_rule_set

router = APIRouter(prefix="/api/v1/firewall", tags=["firewall"])


def _ip(req: Request) -> str | None:
    return req.client.host if req.client else None


@router.get("/devices", response_model=list[DeviceOut])
def list_devices(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return list(db.query(FirewallDevice).order_by(FirewallDevice.name).all())


@router.post("/devices", response_model=DeviceOut, status_code=201)
def create_device(
    payload: DeviceIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN, Role.NETWORK_REVIEWER)),
):
    creds = None
    if payload.api_key or payload.username:
        creds = json.dumps(
            {k: v for k, v in {
                "api_key": payload.api_key,
                "username": payload.username,
                "password": payload.password,
            }.items() if v}
        )

    device = FirewallDevice(
        name=payload.name,
        vendor=payload.vendor,
        hostname=payload.hostname,
        api_version=payload.api_version,
        notes=payload.notes,
    )
    db.add(device)
    db.flush()
    if creds:
        device.encrypted_credentials = encrypt(creds, aad=device.id)
    record(db, actor=user, action="firewall.device.create", object_type="firewall_device", object_id=device.id, source_ip=_ip(request), after={"name": device.name, "vendor": device.vendor, "hostname": device.hostname})
    db.commit()
    db.refresh(device)
    return device


@router.post("/devices/{device_id}/test")
def test_device(device_id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN, Role.NETWORK_REVIEWER, Role.FIREWALL_IMPLEMENTER))):
    device = db.get(FirewallDevice, device_id)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    adapter = get_adapter(device)
    result = adapter.validate_connection()
    record(db, actor=user, action="firewall.device.test", object_type="firewall_device", object_id=device_id, source_ip=_ip(request), after={"ok": result.get("ok")})
    db.commit()
    return result


@router.post("/preview", response_model=PreviewOut)
def preview(
    payload: GenerateRulesIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NETWORK_REVIEWER, Role.FIREWALL_IMPLEMENTER, Role.ADMIN)),
):
    r = db.get(PPSMRequest, payload.request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "request not found")
    if r.status not in APPROVED_STATUSES:
        # Defense-in-depth: services/firewall also enforces this.
        raise HTTPException(status.HTTP_409_CONFLICT, "request not approved for implementation")
    device = db.get(FirewallDevice, payload.device_id)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "device not found")

    rule_set = materialize_rule_set(db, request=r, device=device, user_id=user.id)
    adapter = get_adapter(device)
    specs = [
        RuleSpec(
            name=rule["name"],
            description=rule["description"],
            src_addresses=rule["src_addresses"],
            dst_addresses=rule["dst_addresses"],
            src_zones=rule["src_zones"],
            dst_zones=rule["dst_zones"],
            protocol=rule["protocol"],
            service=rule["service"],
            action=rule["action"],
            log=rule["log"],
            tags=rule["tags"],
        )
        for rule in rule_set.payload["rules"]
    ]
    diff = adapter.diff(specs)
    rollback_plan = {"snapshot": adapter.fetch_current_rules()}

    cr = FirewallChangeRequest(
        rule_set_id=rule_set.id,
        status=ChangeStatus.PREVIEW_READY.value,
        requested_by=user.id,
        diff=diff,
        rollback_plan=rollback_plan,
    )
    db.add(cr)
    db.flush()
    record(db, actor=user, action="firewall.preview", object_type="firewall_change_request", object_id=cr.id, source_ip=_ip(request), after={"add": len(diff.get("add", [])), "modify": len(diff.get("modify", [])), "remove": len(diff.get("remove", []))})
    db.commit()
    db.refresh(rule_set)
    return PreviewOut(
        rule_set_id=rule_set.id,
        change_request_id=cr.id,
        rules=[FirewallRuleOut.model_validate(rl) for rl in rule_set.rules],
        diff=diff,
        rollback_plan=rollback_plan,
    )


@router.post("/apply")
def apply_change(
    payload: ApplyIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.FIREWALL_IMPLEMENTER, Role.ADMIN)),
):
    cr = db.get(FirewallChangeRequest, payload.change_request_id)
    if not cr:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    rs = db.get(FirewallRuleSet, cr.rule_set_id)
    if rs is None:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "rule set missing")
    req = db.get(PPSMRequest, rs.request_id)
    if req is None or req.status not in APPROVED_STATUSES:
        # Hard guard.
        raise HTTPException(status.HTTP_409_CONFLICT, "request no longer approved")
    if cr.status not in {ChangeStatus.PREVIEW_READY.value, ChangeStatus.AWAITING_IMPLEMENTER.value, ChangeStatus.SCHEDULED.value}:
        raise HTTPException(status.HTTP_409_CONFLICT, f"change in status {cr.status}")

    device = db.get(FirewallDevice, rs.device_id)
    adapter = get_adapter(device)
    specs = [
        RuleSpec(
            name=rule["name"],
            description=rule["description"],
            src_addresses=rule["src_addresses"],
            dst_addresses=rule["dst_addresses"],
            src_zones=rule["src_zones"],
            dst_zones=rule["dst_zones"],
            protocol=rule["protocol"],
            service=rule["service"],
            action=rule["action"],
            log=rule["log"],
            tags=rule["tags"],
        )
        for rule in rs.payload["rules"]
    ]
    cr.status = ChangeStatus.APPLYING.value if not payload.dry_run else ChangeStatus.PREVIEW_READY.value
    if payload.change_window_start:
        cr.change_window_start = payload.change_window_start
    if payload.change_window_end:
        cr.change_window_end = payload.change_window_end
    if payload.ticket_ref:
        cr.ticket_ref = payload.ticket_ref
    db.flush()

    try:
        result = adapter.apply(specs, dry_run=payload.dry_run)
    except Exception as e:  # noqa: BLE001
        cr.status = ChangeStatus.FAILED.value
        db.add(ImplementationResult(change_request_id=cr.id, phase="apply", success=False, error=str(e)))
        record(db, actor=user, action="firewall.apply", object_type="firewall_change_request", object_id=cr.id, source_ip=_ip(request), result="failure", error=str(e))
        db.commit()
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, str(e)) from e

    if payload.dry_run:
        db.add(ImplementationResult(change_request_id=cr.id, phase="dry_run", success=True, output=result))
        record(db, actor=user, action="firewall.dry_run", object_type="firewall_change_request", object_id=cr.id, source_ip=_ip(request), after={"diff_summary": {k: len(v) for k, v in (result.get("diff") or {}).items()}})
    else:
        verify = adapter.verify(specs)
        success = bool(verify.get("ok"))
        cr.status = ChangeStatus.APPLIED.value if success else ChangeStatus.FAILED.value
        db.add(ImplementationResult(change_request_id=cr.id, phase="apply", success=success, output=result))
        db.add(ImplementationResult(change_request_id=cr.id, phase="verify", success=success, output=verify))
        if success:
            cr.status = ChangeStatus.VERIFIED.value
            req.status = RequestStatus.IMPLEMENTED.value
        record(db, actor=user, action="firewall.apply", object_type="firewall_change_request", object_id=cr.id, source_ip=_ip(request), result="success" if success else "failure", after={"verify": verify})
    db.commit()
    return {"change_request_id": cr.id, "dry_run": payload.dry_run, "status": cr.status, "result": result}


@router.post("/rollback")
def rollback(change_request_id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(require_roles(Role.FIREWALL_IMPLEMENTER, Role.ADMIN))):
    cr = db.get(FirewallChangeRequest, change_request_id)
    if not cr:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    rs = db.get(FirewallRuleSet, cr.rule_set_id)
    device = db.get(FirewallDevice, rs.device_id)
    adapter = get_adapter(device)
    result = adapter.rollback(cr.rollback_plan or {})
    cr.status = ChangeStatus.ROLLED_BACK.value
    db.add(ImplementationResult(change_request_id=cr.id, phase="rollback", success=bool(result.get("ok")), output=result))
    record(db, actor=user, action="firewall.rollback", object_type="firewall_change_request", object_id=cr.id, source_ip=_ip(request), after=result)
    db.commit()
    return result


@router.get("/devices/{device_id}/drift")
def device_drift(device_id: str, db: Session = Depends(get_db), user: User = Depends(require_roles(Role.NETWORK_REVIEWER, Role.SECURITY_REVIEWER, Role.AUDITOR, Role.ADMIN))):
    device = db.get(FirewallDevice, device_id)
    if not device:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not found")
    return detect_drift(db, device)
