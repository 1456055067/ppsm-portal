from __future__ import annotations

import os

# Force in-memory SQLite for tests before settings are imported anywhere.
os.environ.setdefault("PPSM_DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("PPSM_SECRET_KEY", "test-secret-key-32-bytes-long!!!!")
os.environ.setdefault("PPSM_ENCRYPTION_KEY", "test-enc-key-must-be-32-bytes!!!!")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

# Patch session module to use SQLite shared in-memory
import app.db.session as session_mod

_engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    future=True,
)
_TestingSession = sessionmaker(bind=_engine, autoflush=False, autocommit=False, expire_on_commit=False)
session_mod.engine = _engine
session_mod.SessionLocal = _TestingSession

from app.core.security import Role, hash_password  # noqa: E402
from app.db.session import Base  # noqa: E402
from app.main import app  # noqa: E402
from app.models.firewall import DeviceVendor, FirewallDevice  # noqa: E402
from app.models.org import InformationSystem, Organization  # noqa: E402
from app.models.ppsm import ATOPackage  # noqa: E402
from app.models.user import User  # noqa: E402


def _seed(db) -> dict:
    org = Organization(name="Test Org", short_name="TST")
    db.add(org)
    db.flush()
    sys_ = InformationSystem(
        name="Test System", short_name="TSYS", emass_id="42", organization_id=org.id, poc_email="p@example.mil"
    )
    db.add(sys_)
    db.flush()
    pkg = ATOPackage(name="Test Pkg", system_id=sys_.id)
    db.add(pkg)
    db.flush()

    users: dict[str, User] = {}
    role_users = {
        "admin": [Role.ADMIN.value],
        "requester": [Role.REQUESTER.value],
        "sec": [Role.SECURITY_REVIEWER.value],
        "net": [Role.NETWORK_REVIEWER.value],
        "issm": [Role.ISSM.value],
        "ao": [Role.AO.value],
        "fw": [Role.FIREWALL_IMPLEMENTER.value],
        "auditor": [Role.AUDITOR.value],
    }
    for k, roles in role_users.items():
        u = User(
            email=f"{k}@example.mil",
            full_name=k.title(),
            hashed_password=hash_password("Passw0rd!"),
            roles=roles,
            organization_id=org.id,
        )
        db.add(u)
        users[k] = u
    db.flush()

    device = FirewallDevice(
        name="test-mock", vendor=DeviceVendor.MOCK.value, hostname="mock.local"
    )
    db.add(device)
    db.commit()
    for u in users.values():
        db.refresh(u)
    return {
        "org": org,
        "system": sys_,
        "package": pkg,
        "users": users,
        "device": device,
    }


@pytest.fixture()
def db():
    Base.metadata.drop_all(_engine)
    Base.metadata.create_all(_engine)
    sess = _TestingSession()
    try:
        yield sess
    finally:
        sess.close()


@pytest.fixture()
def seeded(db):
    data = _seed(db)
    return data


@pytest.fixture()
def client(seeded):
    return TestClient(app)


@pytest.fixture()
def login(client):
    def _login(email: str, password: str = "Passw0rd!") -> dict:
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert resp.status_code == 200, resp.text
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _login
