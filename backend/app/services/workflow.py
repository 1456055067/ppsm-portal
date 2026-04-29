"""PPSM approval state machine (CM-3, CM-5).

Drafts cannot bypass approvals through any API path; transitions are gated by
role and previous status. Implementations consult `ALLOWED_TRANSITIONS` and the
caller's roles before mutating state.
"""
from __future__ import annotations

from app.core.security import Role
from app.models.ppsm import RequestStatus

# (from_status, action) -> (required_role, to_status_on_approve, to_status_on_reject)
ALLOWED_TRANSITIONS: dict[tuple[str, str], tuple[Role, str, str]] = {
    (RequestStatus.DRAFT.value, "submit"): (
        Role.REQUESTER,
        RequestStatus.SUBMITTED.value,
        RequestStatus.DRAFT.value,
    ),
    (RequestStatus.SUBMITTED.value, "security_review"): (
        Role.SECURITY_REVIEWER,
        RequestStatus.NETWORK_REVIEW.value,
        RequestStatus.RETURNED_FOR_REWORK.value,
    ),
    (RequestStatus.NETWORK_REVIEW.value, "network_review"): (
        Role.NETWORK_REVIEWER,
        RequestStatus.ISSM_REVIEW.value,
        RequestStatus.RETURNED_FOR_REWORK.value,
    ),
    (RequestStatus.ISSM_REVIEW.value, "issm_review"): (
        Role.ISSM,
        RequestStatus.AO_APPROVAL.value,
        RequestStatus.RETURNED_FOR_REWORK.value,
    ),
    (RequestStatus.AO_APPROVAL.value, "ao_approval"): (
        Role.AO,
        RequestStatus.APPROVED_FOR_IMPLEMENTATION.value,
        RequestStatus.REJECTED.value,
    ),
    (RequestStatus.APPROVED_FOR_IMPLEMENTATION.value, "schedule_implementation"): (
        Role.FIREWALL_IMPLEMENTER,
        RequestStatus.IMPLEMENTATION_PENDING.value,
        RequestStatus.RETURNED_FOR_REWORK.value,
    ),
    (RequestStatus.IMPLEMENTATION_PENDING.value, "mark_implemented"): (
        Role.FIREWALL_IMPLEMENTER,
        RequestStatus.IMPLEMENTED.value,
        RequestStatus.RETURNED_FOR_REWORK.value,
    ),
    (RequestStatus.IMPLEMENTED.value, "validate"): (
        Role.SECURITY_REVIEWER,
        RequestStatus.VALIDATED.value,
        RequestStatus.RETURNED_FOR_REWORK.value,
    ),
}


def next_action_for_status(status: str) -> str | None:
    for (s, action), _ in ALLOWED_TRANSITIONS.items():
        if s == status:
            return action
    return None


def required_role(status: str, action: str) -> Role | None:
    t = ALLOWED_TRANSITIONS.get((status, action))
    return t[0] if t else None


def transition(status: str, action: str, decision: str) -> str | None:
    t = ALLOWED_TRANSITIONS.get((status, action))
    if not t:
        return None
    _, approve_to, reject_to = t
    return approve_to if decision == "approve" else reject_to
