"""Audit trails and executive governance approvals routes for NegotiAgent."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..deps import get_store
from ..store.db import Store

router = APIRouter(prefix="/api/audit", tags=["audit"])


class ApprovalResolution(BaseModel):
    decision: str = Field(..., description="'approved' or 'rejected'")
    notes: str = Field("", description="Justification by human reviewer")


@router.get("")
def list_audit_logs(
    event_type: str | None = Query(None),
    entity_id: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    store: Store = Depends(get_store),
) -> list[dict[str, Any]]:
    return store.list_audit_events(event_type=event_type, entity_id=entity_id, limit=limit)


@router.get("/approvals")
def list_pending_approvals(store: Store = Depends(get_store)) -> list[dict[str, Any]]:
    approvals = store.pending_approvals()
    return [a.to_dict() for a in approvals]


@router.post("/approvals/{approval_id}/resolve")
def resolve_deal_approval(
    approval_id: str,
    payload: ApprovalResolution,
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    appr = store.get_approval(approval_id)
    if not appr:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    appr.status = payload.decision
    appr.decided_by = "Human Commerce Manager"
    appr.decision_notes = payload.notes
    store.save_approval(appr)
    store.record_audit_event("DEAL_APPROVAL_RESOLVED", approval_id, "manager", {
        "status": payload.decision,
        "notes": payload.notes,
    })
    return appr.to_dict()

