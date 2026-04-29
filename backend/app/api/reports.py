from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.firewall import FirewallChangeRequest, FirewallRuleSet
from app.models.ppsm import FlowEntry, PPSMRequest, RequestStatus, RiskLevel
from app.models.user import User

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/active-flows-by-system")
def active_flows_by_system(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    out: dict[str, int] = {}
    for r in db.query(PPSMRequest).filter(PPSMRequest.status.in_([
        RequestStatus.IMPLEMENTED.value,
        RequestStatus.VALIDATED.value,
    ])).all():
        key = r.system_name or "(unknown)"
        out[key] = out.get(key, 0) + len(r.flows)
    return [{"system": k, "flows": v} for k, v in sorted(out.items())]


@router.get("/flows-by-boundary")
def flows_by_boundary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    out: dict[str, int] = {}
    for f in db.query(FlowEntry).all():
        out[f.boundary or "(unknown)"] = out.get(f.boundary or "(unknown)", 0) + 1
    return [{"boundary": k, "count": v} for k, v in sorted(out.items())]


@router.get("/high-risk-flows")
def high_risk_flows(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(FlowEntry).filter(FlowEntry.risk.in_([RiskLevel.HIGH.value, RiskLevel.CRITICAL.value])).all()
    return [
        {
            "flow_id": f.id,
            "request_id": f.request_id,
            "row_no": f.row_no,
            "risk": f.risk,
            "factors": f.risk_factors or [],
            "boundary": f.boundary,
        }
        for f in rows
    ]


@router.get("/expiring")
def expiring(within_days: int = Query(60, ge=1, le=365), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cutoff = date.today() + timedelta(days=within_days)
    rows = db.query(PPSMRequest).filter(PPSMRequest.expiration_date.is_not(None), PPSMRequest.expiration_date <= cutoff).all()
    return [
        {"request_id": r.id, "system_name": r.system_name, "expiration_date": r.expiration_date.isoformat() if r.expiration_date else None, "status": r.status}
        for r in rows
    ]


@router.get("/approved-not-implemented")
def approved_not_implemented(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(PPSMRequest).filter(PPSMRequest.status == RequestStatus.APPROVED_FOR_IMPLEMENTATION.value).all()
    return [{"request_id": r.id, "system_name": r.system_name, "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None} for r in rows]


@router.get("/implemented-without-validation")
def implemented_without_validation(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(PPSMRequest).filter(PPSMRequest.status == RequestStatus.IMPLEMENTED.value).all()
    return [{"request_id": r.id, "system_name": r.system_name} for r in rows]


@router.get("/rejected")
def rejected(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(PPSMRequest).filter(PPSMRequest.status == RequestStatus.REJECTED.value).all()
    return [{"request_id": r.id, "system_name": r.system_name} for r in rows]


@router.get("/recertification-status")
def recertification_status(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    today = date.today()
    out = []
    for r in db.query(PPSMRequest).all():
        days_to_review = None
        if r.review_date:
            days_to_review = (r.review_date - today).days
        out.append({
            "request_id": r.id,
            "system_name": r.system_name,
            "review_date": r.review_date.isoformat() if r.review_date else None,
            "days_to_review": days_to_review,
            "status": r.status,
        })
    return out
