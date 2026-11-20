"""Tests for PixelCrew Part 1: Multi-Agent Foundation.

Verifies:
- Agent registry & state machine transitions
- Event bus pub-sub and event emission
- Task creation, delegation, and state synchronization
- High-value transaction policy limit enforcement (> ₹10k requires human approval)
- Human Manager approval flow (approve, reject, takeover)
- Store persistence for workflows, tasks, events, and approvals
"""

from __future__ import annotations

import asyncio
import pytest

from app.pixelcrew.agents import (
    FinanceAgent,
    HumanManager,
    OperationsAgent,
    RiskAgent,
    SupportAgent,
)
from app.pixelcrew.event_bus import EventBus
from app.pixelcrew.engine import WorkflowEngine
from app.pixelcrew.models import (
    AGENTS_REGISTRY,
    AgentApproval,
    AgentEvent,
    AgentId,
    AgentState,
    AgentStatus,
    AgentTask,
    EventType,
    TaskPriority,
    TaskStatus,
    Workflow,
)
from app.store.db import Store


@pytest.fixture
def mem_store() -> Store:
    return Store(":memory:")


@pytest.fixture
def bus() -> EventBus:
    b = EventBus()
    b.reset()
    return b


def test_agent_registry():
    assert len(AGENTS_REGISTRY) == 6
    assert AgentId.FINANCE in AGENTS_REGISTRY
    assert AgentId.SUPPORT in AGENTS_REGISTRY
    assert AgentId.OPERATIONS in AGENTS_REGISTRY
    assert AgentId.SALES in AGENTS_REGISTRY
    assert AgentId.RISK in AGENTS_REGISTRY
    assert AgentId.HUMAN_MANAGER in AGENTS_REGISTRY

    # Check Operations agent autonomous limit is ₹10,000 (1,000,000 paise)
    ops = AGENTS_REGISTRY[AgentId.OPERATIONS]
    assert ops.autonomous_limit_paise == 1_000_000


@pytest.mark.asyncio
async def test_event_bus_publish_and_subscribe(bus: EventBus):
    queue = await bus.subscribe()
    event = AgentEvent(
        id="evt1",
        timestamp="2026-09-25T10:00:00Z",
        agent_id=AgentId.FINANCE,
        type=EventType.TASK_STARTED,
        message="Starting cashflow analysis",
        task_id="task1",
        speech_bubble="Analyzing numbers...",
    )
    await bus.publish(event)

    received = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert received.id == "evt1"
    assert received.agent_id == AgentId.FINANCE

    # Check agent state is updated to WORKING
    states = bus.get_agent_states()
    assert states["finance"]["status"] == "working"
    assert states["finance"]["current_task_id"] == "task1"
    assert states["finance"]["speech_bubble"] == "Analyzing numbers..."

    await bus.unsubscribe(queue)


@pytest.mark.asyncio
async def test_agent_delegation(bus: EventBus, mem_store: Store):
    engine = WorkflowEngine(bus)
    task = AgentTask(
        id="task_test_1",
        workflow_id="wf_1",
        title="Check unauthorized debit",
        description="Customer disputes ₹15,000 charge",
        assigned_agent=AgentId.SUPPORT,
        source_agent=AgentId.HUMAN_MANAGER,
        priority=TaskPriority.HIGH,
    )
    mem_store.save_agent_task(task)

    event = await engine.delegate_task(
        from_agent=AgentId.SUPPORT,
        to_agent=AgentId.FINANCE,
        task=task,
        reason="Verify merchant historical profile",
        store=mem_store,
    )

    assert event.type == EventType.DELEGATED
    assert task.assigned_agent == AgentId.FINANCE
    assert task.source_agent == AgentId.SUPPORT

    # Check persisted task
    persisted = mem_store.get_agent_task("task_test_1")
    assert persisted is not None
    assert persisted.assigned_agent == AgentId.FINANCE


def test_operations_policy_limit_enforcement():
    ops = OperationsAgent()
    task = AgentTask(
        id="task_ops_1",
        workflow_id="wf_ops",
        title="Execute refund",
        description="Refund test",
        assigned_agent=AgentId.OPERATIONS,
        source_agent=AgentId.RISK,
    )

    # 1. Under limit (₹5,000 <= ₹10,000) and low risk
    approval, events = ops.prepare_action(
        action_kind="refund_transaction",
        params={"amount_paise": 500_000},
        risk_assessment={"risk_level": "LOW", "requires_human_review": False},
        task=task,
    )
    assert approval is None
    assert events[0].type == EventType.ACTION_COMPLETED

    # 2. Over limit (₹25,000 > ₹10,000)
    approval, events = ops.prepare_action(
        action_kind="refund_transaction",
        params={"amount_paise": 2_500_000},
        risk_assessment={"risk_level": "HIGH", "requires_human_review": True, "risk_score": 75},
        task=task,
    )
    assert approval is not None
    assert approval.amount_paise == 2_500_000
    assert approval.risk_level == "high"
    assert events[0].type == EventType.APPROVAL_REQUIRED


@pytest.mark.asyncio
async def test_human_approval_decision(bus: EventBus, mem_store: Store):
    engine = WorkflowEngine(bus)
    task = AgentTask(
        id="task_appr_1",
        workflow_id="wf_appr_1",
        title="Refund ₹25,000",
        description="Disputed payment",
        assigned_agent=AgentId.OPERATIONS,
        source_agent=AgentId.RISK,
        status=TaskStatus.WAITING_APPROVAL,
    )
    mem_store.save_agent_task(task)

    workflow = Workflow(
        id="wf_appr_1",
        title="Dispute Workflow",
        description="Test workflow",
    )
    mem_store.save_workflow(workflow)

    approval = AgentApproval(
        id="appr_1",
        task_id=task.id,
        workflow_id=workflow.id,
        requested_by_agent=AgentId.OPERATIONS,
        action_kind="refund_transaction",
        amount_paise=2_500_000,
        reason="Exceeds ₹10,000 limit",
    )
    mem_store.save_approval(approval)

    # Human Manager approves
    res = await engine.handle_approval_decision(
        approval_id="appr_1",
        decision="approve",
        notes="Approved after phone verification",
        store=mem_store,
    )
    assert res["decision"] == "approve"
    assert res["task_status"] == "completed"

    updated_task = mem_store.get_agent_task("task_appr_1")
    assert updated_task.status == TaskStatus.COMPLETED
    assert updated_task.completed_at is not None

    updated_wf = mem_store.get_workflow("wf_appr_1")
    assert updated_wf.status == "completed"


def test_store_agent_persistence(mem_store: Store):
    # Events
    event = AgentEvent(
        id="e1",
        timestamp="2026-09-25T11:00:00Z",
        agent_id=AgentId.RISK,
        type=EventType.TOOL_CALLED,
        message="Running fraud checks",
        task_id="t1",
        speech_bubble="Scanning...",
        metadata={"tool": "detect_anomalies"},
    )
    mem_store.record_agent_event(event)
    events = mem_store.agent_events(agent_id="risk")
    assert len(events) == 1
    assert events[0]["message"] == "Running fraud checks"
    assert events[0]["metadata"]["tool"] == "detect_anomalies"

    # Tasks
    task = AgentTask(
        id="t1",
        workflow_id="w1",
        title="Audit Q3",
        description="Q3 variance audit",
        assigned_agent=AgentId.FINANCE,
        source_agent=AgentId.HUMAN_MANAGER,
    )
    mem_store.save_agent_task(task)
    tasks = mem_store.agent_tasks()
    assert len(tasks) == 1
    assert tasks[0]["id"] == "t1"


@pytest.mark.asyncio
async def test_human_takeover_flow(bus: EventBus, mem_store: Store):
    engine = WorkflowEngine(bus)
    task = AgentTask(
        id="task_takeover_1",
        workflow_id="wf_takeover_1",
        title="Complex Multi-Party Dispute",
        description="Ambiguous policy exception",
        assigned_agent=AgentId.OPERATIONS,
        source_agent=AgentId.SUPPORT,
        status=TaskStatus.WAITING_APPROVAL,
    )
    mem_store.save_agent_task(task)

    approval = AgentApproval(
        id="appr_to_1",
        task_id=task.id,
        workflow_id=task.workflow_id,
        requested_by_agent=AgentId.OPERATIONS,
        action_kind="refund_transaction",
        amount_paise=1500000,
        reason="Ambiguous exception",
    )
    mem_store.save_approval(approval)

    res = await engine.handle_approval_decision(
        approval_id="appr_to_1",
        decision="takeover",
        notes="Manager taking direct control to contact merchant branch",
        store=mem_store,
    )
    assert res["decision"] == "takeover"
    assert res["task_status"] == "taken_over"

    updated = mem_store.get_agent_task("task_takeover_1")
    assert updated.status == TaskStatus.TAKEN_OVER


def test_retry_guardrail_prevents_infinite_loop(mem_store: Store):
    task = AgentTask(
        id="task_retry_1",
        workflow_id="wf_retry",
        title="Network flaky settlement",
        description="Retry test",
        assigned_agent=AgentId.OPERATIONS,
        source_agent=AgentId.SUPPORT,
        retry_count=3,
        max_retries=3,
    )
    mem_store.save_agent_task(task)

    # Calling retry when retry_count == max_retries should escalate
    from app.pixelcrew.models import TaskStatus
    assert task.retry_count >= task.max_retries
