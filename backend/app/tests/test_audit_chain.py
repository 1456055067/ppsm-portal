from app.models.user import User
from app.services.audit import record, verify_chain


def test_audit_chain_verifies(db):
    db.add(User(id="u1", email="u1@example.mil", full_name="U1", roles=[]))
    db.commit()
    u = db.get(User, "u1")
    for i in range(5):
        record(db, actor=u, action="test", object_type="x", object_id=str(i))
    db.commit()
    ok, last = verify_chain(db)
    assert ok
    assert last == 5


def test_audit_chain_detects_tamper(db):
    from app.models.audit import AuditEvent

    db.add(User(id="u2", email="u2@example.mil", full_name="U2", roles=[]))
    db.commit()
    u = db.get(User, "u2")
    record(db, actor=u, action="test", object_type="x", object_id="1")
    record(db, actor=u, action="test", object_type="x", object_id="2")
    db.commit()
    # Tamper
    ev = db.query(AuditEvent).order_by(AuditEvent.seq).first()
    ev.action = "tampered"
    db.commit()
    ok, _ = verify_chain(db)
    assert not ok
