"""Append-only audit trail with hash chain. AU-2/3/8/9 (see ADR 0003)."""
from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.user import User


def _canonical(d: dict[str, Any]) -> str:
    return json.dumps(d, sort_keys=True, default=str, separators=(",", ":"))


def _row_hash(prev_hash: str, row: dict[str, Any]) -> str:
    h = hashlib.sha256()
    h.update(prev_hash.encode("ascii"))
    h.update(_canonical(row).encode("utf-8"))
    return h.hexdigest()


def record(
    db: Session,
    *,
    actor: User | None,
    action: str,
    object_type: str,
    object_id: str | None = None,
    source_ip: str | None = None,
    user_agent: str | None = None,
    result: str = "success",
    error: str | None = None,
    before: dict | None = None,
    after: dict | None = None,
) -> AuditEvent:
    last = db.execute(select(AuditEvent).order_by(AuditEvent.seq.desc()).limit(1)).scalar_one_or_none()
    prev_hash = last.row_hash if last else ""
    next_seq = (last.seq + 1) if last else 1
    body = {
        "actor_id": actor.id if actor else None,
        "actor_email": actor.email if actor else None,
        "action": action,
        "object_type": object_type,
        "object_id": object_id,
        "source_ip": source_ip,
        "user_agent": user_agent,
        "result": result,
        "error": error,
        "before": before,
        "after": after,
    }
    body["row_hash"] = _row_hash(prev_hash, body)
    event = AuditEvent(
        seq=next_seq,
        actor_id=actor.id if actor else None,
        actor_email=actor.email if actor else None,
        action=action,
        object_type=object_type,
        object_id=object_id,
        source_ip=source_ip,
        user_agent=user_agent,
        result=result,
        error=error,
        before=before,
        after=after,
        prev_hash=prev_hash,
        row_hash=body["row_hash"],
    )
    db.add(event)
    db.flush()
    return event


def verify_chain(db: Session) -> tuple[bool, int]:
    """Recompute the hash chain. Returns (ok, last_seq_verified)."""
    prev = ""
    last_seq = 0
    for ev in db.execute(select(AuditEvent).order_by(AuditEvent.seq.asc())).scalars():
        body = {
            "actor_id": ev.actor_id,
            "actor_email": ev.actor_email,
            "action": ev.action,
            "object_type": ev.object_type,
            "object_id": ev.object_id,
            "source_ip": ev.source_ip,
            "user_agent": ev.user_agent,
            "result": ev.result,
            "error": ev.error,
            "before": ev.before,
            "after": ev.after,
        }
        body["row_hash"] = _row_hash(prev, body)
        if body["row_hash"] != ev.row_hash or ev.prev_hash != prev:
            return False, last_seq
        prev = ev.row_hash
        last_seq = ev.seq
    return True, last_seq
