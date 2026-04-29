from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import Role
from app.db.session import get_db
from app.models.org import InformationSystem, Organization
from app.models.ppsm import ATOPackage
from app.models.user import User

router = APIRouter(prefix="/api/v1", tags=["orgs"])


class OrgIn(BaseModel):
    name: str
    short_name: str | None = None
    description: str | None = None


class OrgOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    short_name: str | None = None
    description: str | None = None


class SystemIn(BaseModel):
    name: str
    short_name: str | None = None
    emass_id: str | None = None
    ditpr_id: str | None = None
    version_release: str | None = None
    owner_name: str | None = None
    poc_name: str | None = None
    poc_phone: str | None = None
    poc_email: str | None = None
    organization_id: str


class SystemOut(SystemIn):
    model_config = ConfigDict(from_attributes=True)
    id: str


class PackageIn(BaseModel):
    name: str
    system_id: str
    notes: str | None = None


class PackageOut(PackageIn):
    model_config = ConfigDict(from_attributes=True)
    id: str


@router.get("/organizations", response_model=list[OrgOut])
def list_orgs(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return list(db.query(Organization).order_by(Organization.name).all())


@router.post("/organizations", response_model=OrgOut, status_code=201)
def create_org(payload: OrgIn, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    org = Organization(**payload.model_dump())
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


@router.get("/systems", response_model=list[SystemOut])
def list_systems(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return list(db.query(InformationSystem).order_by(InformationSystem.name).all())


@router.post("/systems", response_model=SystemOut, status_code=201)
def create_system(
    payload: SystemIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN, Role.SYSTEM_OWNER)),
):
    if not db.get(Organization, payload.organization_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown organization")
    s = InformationSystem(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.get("/packages", response_model=list[PackageOut])
def list_packages(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return list(db.query(ATOPackage).order_by(ATOPackage.name).all())


@router.post("/packages", response_model=PackageOut, status_code=201)
def create_package(
    payload: PackageIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN, Role.SYSTEM_OWNER, Role.REQUESTER)),
):
    if not db.get(InformationSystem, payload.system_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown system")
    p = ATOPackage(**payload.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p
