"""PixelCrew API Routes.

Exposes endpoints for:
- Agent team registry and live state machine status
- Real-time Server-Sent Events (SSE) stream (`/api/pixelcrew/events/stream`)
- Activity log and event history
- Task management and multi-agent delegation
- Human approval center (approve / reject / takeover)
- Interactive demo runner
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, Request
from sse_starlette.sse import EventSourceResponse

from ..deps import get_snapshot, get_store
from ..pixelcrew.models import (
    AGENTS_REGISTRY,
    AgentId,
    AgentTask,
    EventType,
    TaskPriority,
    TaskStatus,
    Workflow,
    utc_now_iso,
)
from ..pixelcrew.service import get_event_bus, get_workflow_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pixelcrew", tags=["pixelcrew"])


@router.get("/agents")
def list_agents() -> dict[str, Any]:
    """Returns static agent definitions merged with live state machine statuses."""
    bus = get_event_bus()
    live_states = bus.get_agent_states()

    agents_data = []
    for agent_id, defn in AGENTS_REGISTRY.items():
        state = live_states.get(agent_id.value, {})
        agents_data.append(
            {
                "id": defn.id.value,
                "name": defn.name,
                "role_title": defn.role_title,
                "department": defn.department,
                "description": defn.description,
                "autonomous_limit_paise": defn.autonomous_limit_paise,
                "capabilities": defn.capabilities,
                "color": defn.color,
                "avatar_slug": defn.avatar_slug,
                "desk_coordinates": list(defn.desk_coordinates),
                "state": state,
            }
        )
    return {"agents": agents_data}


@router.get("/events")
def list_events(
    limit: int = Query(50, ge=1, le=500),
    agent_id: str | None = None,
    task_id: str | None = None,
    workflow_id: str | None = None,
) -> dict[str, Any]:
    """Returns historical event feed from SQLite store."""
    store = get_store()
    rows = store.agent_events(
        limit=limit,
        agent_id=agent_id,
        task_id=task_id,
        workflow_id=workflow_id,
    )
    return {"events": rows, "count": len(rows)}


@router.get("/events/stream")
async def stream_events(request: Request) -> EventSourceResponse:
    """Server-Sent Events (SSE) endpoint for real-time frontend visualization."""
    bus = get_event_bus()
    queue = await bus.subscribe()

    async def event_generator():
        try:
            # Yield initial handshake event
            yield {
                "event": "connected",
                "data": json.dumps({"status": "connected", "timestamp": utc_now_iso()}),
            }

            while True:
                # Disconnect if client leaves
                if await request.is_disconnected():
                    break

                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield {
                        "event": "agent_event",
                        "data": json.dumps(event.to_dict()),
                    }
                except asyncio.TimeoutError:
                    # Keep-alive heartbeat comment
                    yield {"event": "ping", "data": json.dumps({"timestamp": utc_now_iso()})}

        finally:
            await bus.unsubscribe(queue)

    return EventSourceResponse(event_generator())


@router.get("/tasks")
def list_tasks(
    status: str | None = None,
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, Any]:
    """Returns task board items filtered by status."""
    store = get_store()
    tasks = store.agent_tasks(status=status, limit=limit)
    return {"tasks": tasks, "count": len(tasks)}


@router.get("/tasks/{task_id}")
def get_task(task_id: str) -> dict[str, Any]:
    """Returns details, context, and outcomes for a single task."""
    store = get_store()
    task = store.get_agent_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    events = store.agent_events(task_id=task_id, limit=50)
    return {"task": task.to_dict(), "events": events}


@router.post("/tasks")
async def create_task(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Manually creates a new task assigned to an agent."""
    title = str(payload.get("title", "")).strip()
    if not title:
        raise HTTPException(status_code=422, detail="Task title is required.")

    assigned_agent_raw = str(payload.get("assigned_agent", "support"))
    try:
        assigned_agent = AgentId(assigned_agent_raw)
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Invalid agent '{assigned_agent_raw}'")

    priority_raw = str(payload.get("priority", "medium"))
    try:
        priority = TaskPriority(priority_raw)
    except ValueError:
        priority = TaskPriority.MEDIUM

    store = get_store()
    bus = get_event_bus()

    import uuid
    workflow_id = str(payload.get("workflow_id") or f"wf_{uuid.uuid4().hex[:8]}")
    task_id = f"task_{uuid.uuid4().hex[:8]}"

    task = AgentTask(
        id=task_id,
        workflow_id=workflow_id,
        title=title,
        description=str(payload.get("description", "")),
        assigned_agent=assigned_agent,
        source_agent=AgentId.HUMAN_MANAGER,
        priority=priority,
        status=TaskStatus.NEW,
        current_step="Created by Human Manager",
        context=payload.get("context") or {},
    )
    store.save_agent_task(task)

    from ..pixelcrew.models import AgentEvent
    event = AgentEvent(
        id=uuid.uuid4().hex[:12],
        timestamp=utc_now_iso(),
        agent_id=assigned_agent,
        type=EventType.TASK_CREATED,
        message=f"New task assigned to {AGENTS_REGISTRY[assigned_agent].name}: {title}",
        task_id=task.id,
        workflow_id=workflow_id,
        speech_bubble=f"Received: {title[:28]}...",
        metadata={"priority": priority.value},
    )
    await bus.publish(event, store=store)

    return {"ok": True, "task": task.to_dict()}


@router.post("/delegate")
async def delegate_task(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Explicitly delegates a task between two agents."""
    task_id = str(payload.get("task_id", "")).strip()
    from_agent_str = str(payload.get("from_agent", "")).strip()
    to_agent_str = str(payload.get("to_agent", "")).strip()
    reason = str(payload.get("reason", "Collaborative delegation")).strip()

    try:
        from_agent = AgentId(from_agent_str)
        to_agent = AgentId(to_agent_str)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    store = get_store()
    task = store.get_agent_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    engine = get_workflow_engine()
    event = await engine.delegate_task(
        from_agent=from_agent,
        to_agent=to_agent,
        task=task,
        reason=reason,
        store=store,
    )
    return {"ok": True, "delegated_event": event.to_dict(), "task": task.to_dict()}


@router.get("/approvals")
def list_approvals() -> dict[str, Any]:
    """Lists all pending approvals awaiting the Human Manager."""
    store = get_store()
    items = store.pending_approvals()
    return {"approvals": items, "count": len(items)}


@router.post("/approvals/{approval_id}/decision")
async def decide_approval(
    approval_id: str,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Applies Human Manager decision (approve, reject, takeover) to an approval card."""
    decision = str(payload.get("decision", "")).strip().lower()
    if decision not in ("approve", "reject", "takeover"):
        raise HTTPException(status_code=422, detail="Decision must be 'approve', 'reject', or 'takeover'")

    notes = str(payload.get("notes", "")).strip()
    store = get_store()
    engine = get_workflow_engine()

    try:
        res = await engine.handle_approval_decision(
            approval_id=approval_id,
            decision=decision,
            notes=notes,
            store=store,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return {"ok": True, "result": res}


@router.post("/demo/start")
async def start_demo_scenario(
    payload: dict[str, Any] = Body(default={}),
) -> dict[str, Any]:
    """Starts the canonical multi-agent financial scenario asynchronously."""
    engine = get_workflow_engine()
    store = get_store()
    snapshot = get_snapshot()

    amount_paise = int(payload.get("amount_paise", 2_500_000))  # Default ₹25,000
    merchant = str(payload.get("merchant", "CloudTech AWS Mumbai"))
    query = str(
        payload.get("query")
        or f"Investigate this suspicious ₹{amount_paise / 100:,.0f} transaction and determine what we should do."
    )
    delay_sec = float(payload.get("step_delay", 0.6))

    # Run in background so endpoint returns immediately with workflow ID
    asyncio.create_task(
        engine.run_scenario_suspicious_txn(
            customer_id=str(payload.get("customer_id", "cust_priya_m")),
            txn_id=str(payload.get("txn_id", "tx_48291")),
            amount_paise=amount_paise,
            merchant=merchant,
            query=query,
            snapshot=snapshot,
            store=store,
            auto_delay_sec=delay_sec,
        )
    )

    return {
        "ok": True,
        "message": f"Demo scenario started: {query}",
        "scenario": {
            "amount_paise": amount_paise,
            "merchant": merchant,
            "chain": ["Support Agent", "Finance Agent", "Risk Agent", "Operations Agent", "Human Manager"],
        },
    }


@router.post("/reset")
def reset_office() -> dict[str, Any]:
    """Resets live agent states to idle positions."""
    bus = get_event_bus()
    bus.reset()
    return {"ok": True, "message": "PixelCrew agents reset to idle positions."}


@router.post("/tasks/{task_id}/takeover")
async def takeover_task(
    task_id: str,
    payload: dict[str, Any] = Body(default={}),
) -> dict[str, Any]:
    """Human manager takes over an in-progress or waiting task."""
    store = get_store()
    bus = get_event_bus()
    task = store.get_agent_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    reason = str(payload.get("reason", "Direct manager takeover")).strip()
    task.status = TaskStatus.TAKEN_OVER
    task.current_step = f"Taken over by Human Manager: {reason}"
    task.assigned_agent = AgentId.HUMAN_MANAGER
    task.updated_at = utc_now_iso()
    store.save_agent_task(task)

    from ..pixelcrew.models import AgentEvent
    import uuid

    event = AgentEvent(
        id=uuid.uuid4().hex[:12],
        timestamp=utc_now_iso(),
        agent_id=AgentId.HUMAN_MANAGER,
        type=EventType.TAKEN_OVER,
        message=f"Human Manager took over task '{task.title}'. Autonomous agents paused.",
        task_id=task.id,
        workflow_id=task.workflow_id,
        speech_bubble="Task locked to Human Manager.",
        metadata={"reason": reason, "previous_agent": task.source_agent.value},
    )
    await bus.publish(event, store=store)
    return {"ok": True, "task": task.to_dict()}


@router.post("/tasks/{task_id}/escalate")
async def escalate_task(
    task_id: str,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Intelligently escalates a task to the Human Manager with context."""
    store = get_store()
    bus = get_event_bus()
    task = store.get_agent_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    why = str(payload.get("why_escalated", "Policy limit or risk threshold reached")).strip()
    checked = str(payload.get("what_checked", "Ledger records and risk indicators")).strip()
    recommends = str(payload.get("what_recommends", "Manual human review required")).strip()
    decide = str(payload.get("what_human_decides", "Approve or reject exception")).strip()

    task.status = TaskStatus.ESCALATED
    task.current_step = f"Escalated to Human Manager: {why}"
    task.updated_at = utc_now_iso()
    task.context["escalation"] = {
        "why_escalated": why,
        "what_checked": checked,
        "what_recommends": recommends,
        "what_human_decides": decide,
        "escalated_at": utc_now_iso(),
    }
    store.save_agent_task(task)

    from ..pixelcrew.models import AgentEvent
    import uuid

    event = AgentEvent(
        id=uuid.uuid4().hex[:12],
        timestamp=utc_now_iso(),
        agent_id=task.assigned_agent,
        type=EventType.ESCALATED,
        message=f"Task '{task.title}' ESCALATED to Human Manager: {why}",
        task_id=task.id,
        workflow_id=task.workflow_id,
        speech_bubble=f"Escalated: {why[:32]}...",
        metadata=task.context["escalation"],
    )
    await bus.publish(event, store=store)
    return {"ok": True, "task": task.to_dict()}


@router.post("/tasks/{task_id}/retry")
async def retry_task(
    task_id: str,
    payload: dict[str, Any] = Body(default={}),
) -> dict[str, Any]:
    """Controlled safe retry adhering to max_retries limit."""
    store = get_store()
    bus = get_event_bus()
    task = store.get_agent_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.retry_count >= task.max_retries:
        # Prevent infinite loop: Automatically escalate
        task.status = TaskStatus.ESCALATED
        task.error = f"Max retry limit ({task.max_retries}) reached. Escalating to Human Manager."
        task.updated_at = utc_now_iso()
        store.save_agent_task(task)

        from ..pixelcrew.models import AgentEvent
        import uuid

        event = AgentEvent(
            id=uuid.uuid4().hex[:12],
            timestamp=utc_now_iso(),
            agent_id=task.assigned_agent,
            type=EventType.ESCALATED,
            message=f"Task '{task.title}' exceeded retry limit ({task.max_retries}). Escalating to Human Manager.",
            task_id=task.id,
            workflow_id=task.workflow_id,
            speech_bubble="Retry limit reached. Escalating...",
            metadata={"retry_count": task.retry_count, "max_retries": task.max_retries},
        )
        await bus.publish(event, store=store)
        return {
            "ok": False,
            "escalated": True,
            "message": "Max retries exceeded; task escalated to Human Manager.",
            "task": task.to_dict(),
        }

    task.retry_count += 1
    task.status = TaskStatus.IN_PROGRESS
    task.current_step = f"Retrying task (attempt {task.retry_count}/{task.max_retries})"
    task.updated_at = utc_now_iso()
    store.save_agent_task(task)

    from ..pixelcrew.models import AgentEvent
    import uuid

    event = AgentEvent(
        id=uuid.uuid4().hex[:12],
        timestamp=utc_now_iso(),
        agent_id=task.assigned_agent,
        type=EventType.TASK_STARTED,
        message=f"Retrying task '{task.title}' (attempt {task.retry_count}/{task.max_retries}).",
        task_id=task.id,
        workflow_id=task.workflow_id,
        speech_bubble=f"Retrying... ({task.retry_count}/{task.max_retries})",
        metadata={"attempt": task.retry_count},
    )
    await bus.publish(event, store=store)
    return {"ok": True, "retrying": True, "task": task.to_dict()}


@router.get("/analytics")
def get_analytics() -> dict[str, Any]:
    """Returns aggregated team performance metrics, per-agent stats, and activity heatmap."""
    store = get_store()
    return store.pixelcrew_analytics()


@router.get("/workflows")
def list_workflows(limit: int = 50) -> dict[str, Any]:
    """Returns list of all active and completed multi-agent workflows."""
    store = get_store()
    rows = store.agent_workflows(limit=limit)
    return {"workflows": rows, "count": len(rows)}


@router.get("/workflows/{workflow_id}")
def get_workflow_timeline(workflow_id: str) -> dict[str, Any]:
    """Returns detailed timeline, all task steps, and audit events for a workflow."""
    store = get_store()
    timeline = store.workflow_timeline(workflow_id)
    if not timeline:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return timeline

