"""Seed demo organization, users, system, ATO package, and a mock firewall device.

Run inside the backend container: `python -m app.cli.seed`
"""
from __future__ import annotations

from app.core.security import Role, hash_password
from app.db.session import Base, SessionLocal, engine
from app.models.firewall import DeviceVendor, FirewallDevice
from app.models.org import InformationSystem, Organization
from app.models.ppsm import ATOPackage
from app.models.user import User


def main() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("seed: users already exist, skipping")
            return
        org = Organization(name="Example Org", short_name="EXO")
        db.add(org)
        db.flush()

        sys = InformationSystem(
            name="Example System",
            short_name="EXSYS",
            emass_id="123456",
            ditpr_id="78910",
            version_release="1.0",
            owner_name="Demo Owner",
            poc_name="Demo POC",
            poc_phone="555-555-5555",
            poc_email="poc@example.mil",
            organization_id=org.id,
        )
        db.add(sys)
        db.flush()

        package = ATOPackage(name="EXSYS Initial ATO", system_id=sys.id, notes="Demo ATO package")
        db.add(package)

        users = [
            ("admin@example.mil", "Demo Admin", [Role.ADMIN.value]),
            ("requester@example.mil", "Demo Requester", [Role.REQUESTER.value]),
            ("owner@example.mil", "Demo Owner", [Role.SYSTEM_OWNER.value]),
            ("sec@example.mil", "Demo Security Reviewer", [Role.SECURITY_REVIEWER.value]),
            ("net@example.mil", "Demo Network Reviewer", [Role.NETWORK_REVIEWER.value]),
            ("issm@example.mil", "Demo ISSM", [Role.ISSM.value]),
            ("ao@example.mil", "Demo AO", [Role.AO.value]),
            ("fw@example.mil", "Demo Firewall Implementer", [Role.FIREWALL_IMPLEMENTER.value]),
            ("audit@example.mil", "Demo Auditor", [Role.AUDITOR.value]),
        ]
        for email, name, roles in users:
            db.add(
                User(
                    email=email,
                    full_name=name,
                    hashed_password=hash_password("Passw0rd!"),
                    roles=roles,
                    organization_id=org.id,
                )
            )

        device = FirewallDevice(
            name="lab-mock-fw",
            vendor=DeviceVendor.MOCK.value,
            hostname="mock-firewall.local",
            notes="Mock device for local development.",
        )
        db.add(device)

        db.commit()
        print("seed: done. demo password is 'Passw0rd!' — change it.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
