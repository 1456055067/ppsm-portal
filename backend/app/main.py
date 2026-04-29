"""FastAPI app entry point.

Wires all routers, OpenAPI metadata, structured logging, CORS.
"""
from __future__ import annotations

import logging

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import audit as audit_api
from app.api import auth as auth_api
from app.api import firewall as firewall_api
from app.api import orgs as orgs_api
from app.api import ppsm as ppsm_api
from app.api import reports as reports_api
from app.core.config import get_settings


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    )


_configure_logging()
settings = get_settings()

app = FastAPI(
    title="PPSM Portal API",
    version="0.1.0",
    description=(
        "PPSM (Ports, Protocols, Services Management) portal — replaces the manual "
        "`PPSM.xlsm` workbook workflow with auditable submission, validation, "
        "approval, and firewall rule generation."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    # Basic readiness; expanded to probe DB in prod deployment.
    return {"status": "ready"}


app.include_router(auth_api.router)
app.include_router(orgs_api.router)
app.include_router(ppsm_api.router)
app.include_router(firewall_api.router)
app.include_router(audit_api.router)
app.include_router(reports_api.router)
