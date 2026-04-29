from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.security import Role
from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.user import User
from app.services.audit import verify_chain

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("")
def list_events(
    limit: int = Query(100, le=1000),
    object_type: str | None = None,
    object_id: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.AUDITOR, Role.ADMIN, Role.ISSM)),
):
    q = db.query(AuditEvent).order_by(AuditEvent.seq.desc())
    if object_type:
        q = q.filter(AuditEvent.object_type == object_type)
    if object_id:
        q = q.filter(AuditEvent.object_id == object_id)
    events = q.limit(limit).all()
    return [
        {
            "id": e.id,
            "seq": e.seq,
            "when": e.created_at.isoformat(),
            "actor_email": e.actor_email,
            "action": e.action,
            "object_type": e.object_type,
            "object_id": e.object_id,
            "source_ip": e.source_ip,
            "result": e.result,
            "error": e.error,
            "row_hash": e.row_hash,
        }
        for e in events
    ]


@router.post("/verify")
def verify(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.AUDITOR, Role.ADMIN))):
    ok, last_seq = verify_chain(db)
    return {"ok": ok, "last_seq_verified": last_seq}
