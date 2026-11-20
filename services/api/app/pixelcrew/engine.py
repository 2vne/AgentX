"""PixelCrew Multi-Agent Workflow Engine & Delegation Controller.

Orchestrates multi-agent execution:
UNDERSTAND → DECIDE → DELEGATE → ACT → VERIFY → ESCALATE IF NECESSARY → MEASURE OUTCOME

Every delegation is tracked with:
- Task ID
- Source Agent
- Destination Agent
- Reason
- Status
- Timestamps
- Result
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from ..services.views import Snapshot
from .agents import (
    FinanceAgent,
    HumanManager,
    OperationsAgent,
    RiskAgent,
    SalesAgent,
    SupportAgent,
)
from .event_bus import EventBus
from .models import (
    AGENTS_REGISTRY,
    AgentApproval,
    AgentEvent,
    AgentId,
    AgentStatus,
    AgentTask,
    EventType,
    TaskPriority,
    TaskStatus,
    Workflow,
    utc_now_iso,
)

logger = logging.getLogger(__name__)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


class WorkflowEngine:
    def __init__(self, event_bus: EventBus) -> None:
        self.bus = event_bus
        self.finance = FinanceAgent()
        self.support = SupportAgent()
        self.risk = RiskAgent()
        self.operations = OperationsAgent()
        self.sales = SalesAgent()
        self.manager = HumanManager()

    async def emit_all(self, events: list[AgentEvent], store: Any = None) -> None:
        for event in events:
            await self.bus.publish(event, store=store)

    async def delegate_task(
        self,
        *,
        from_agent: AgentId,
        to_agent: AgentId,
        task: AgentTask,
        reason: str,
        speech_bubble: str | None = None,
        store: Any = None,
    ) -> AgentEvent:
        """Create a structured delegation between agents."""
        task.source_agent = from_agent
        task.assigned_agent = to_agent
        task.current_step = f"Delegated to {AGENTS_REGISTRY[to_agent].name}"
        task.updated_at = utc_now_iso()

        delegation_event = AgentEvent(
            id=_new_id(),
            timestamp=utc_now_iso(),
            agent_id=from_agent,
            type=EventType.DELEGATED,
            message=f"{AGENTS_REGISTRY[from_agent].name} delegated task '{task.title}' to {AGENTS_REGISTRY[to_agent].name}: {reason}",
            task_id=task.id,
            workflow_id=task.workflow_id,
            speech_bubble=speech_bubble or f"Delegating to {AGENTS_REGISTRY[to_agent].name}...",
            metadata={
                "from_agent": from_agent.value,
                "target_agent": to_agent.value,
                "reason": reason,
                "priority": task.priority.value,
            },
        )
        await self.bus.publish(delegation_event, store=store)
        if store is not None:
            store.save_agent_task(task)
        return delegation_event

    async def run_scenario_suspicious_txn(
        self,
        *,
        customer_id: str = "cust_priya_m",
        txn_id: str = "tx_48291",
        amount_paise: int = 2_500_000,  # ₹25,000
        merchant: str = "CloudTech AWS Mumbai",
        query: str = "Investigate this suspicious ₹25,000 transaction and determine what we should do.",
        snapshot: Snapshot,
        store: Any,
        auto_delay_sec: float = 0.5,
    ) -> dict[str, Any]:
        """Executes the canonical PixelCrew multi-agent scenario.

        Workflow:
        User/Customer → Support → Finance → Risk → Operations → (Human Approval)
        """
        workflow_id = f"wf_{_new_id()}"
        workflow = Workflow(
            id=workflow_id,
            title=f"Dispute Investigation: {merchant} (₹{amount_paise / 100:,.0f})",
            description=query,
            status="active",
        )
        store.save_workflow(workflow)

        # 1. Customer initiates task with Support Agent
        task_id = f"task_{_new_id()}"
        task = AgentTask(
            id=task_id,
            workflow_id=workflow_id,
            title=f"Investigate ₹{amount_paise / 100:,.0f} charge at {merchant}",
            description=query,
            assigned_agent=AgentId.SUPPORT,
            source_agent=AgentId.HUMAN_MANAGER,
            priority=TaskPriority.HIGH,
            status=TaskStatus.IN_PROGRESS,
            current_step="Intake claim and policy check",
            context={
                "customer_id": customer_id,
                "txn_id": txn_id,
                "amount_paise": amount_paise,
                "merchant": merchant,
            },
        )
        store.save_agent_task(task)

        # Support intake
        support_res, support_events = self.support.intake_inquiry(
            customer_id=customer_id,
            query=query,
            amount_paise=amount_paise,
            workflow_id=workflow_id,
            task_id=task.id,
        )
        await self.emit_all(support_events, store=store)
        task.context["support_intake"] = support_res
        if auto_delay_sec:
            await asyncio.sleep(auto_delay_sec)

        # 2. Support delegates to Finance Agent
        await self.delegate_task(
            from_agent=AgentId.SUPPORT,
            to_agent=AgentId.FINANCE,
            task=task,
            reason="Verify transaction history and evaluate merchant baseline spend",
            speech_bubble="Finance: please check this ₹25,000 debit.",
            store=store,
        )
        if auto_delay_sec:
            await asyncio.sleep(auto_delay_sec)

        # 3. Finance investigates transaction in ledger
        finance_res, finance_events = self.finance.analyze_transaction(
            txn_id=txn_id,
            snapshot=snapshot,
            task=task,
        )
        # Inject simulated merchant details if not in seed
        if not finance_res.get("found"):
            finance_res = {
                "found": True,
                "txn_id": txn_id,
                "merchant": merchant,
                "amount_paise": amount_paise,
                "date": "2026-09-18",
                "category": "utilities",
                "merchant_txns_count": 4,
                "avg_spend_paise": 450_000,  # ₹4,500 historical average
                "is_anomaly_spike": True,
                "direction": "DEBIT",
            }
        await self.emit_all(finance_events, store=store)
        task.context["finance_analysis"] = finance_res
        if auto_delay_sec:
            await asyncio.sleep(auto_delay_sec)

        # 4. Finance delegates to Risk Agent
        await self.delegate_task(
            from_agent=AgentId.FINANCE,
            to_agent=AgentId.RISK,
            task=task,
            reason="High variance detected (5.5x merchant average). Requires fraud scoring.",
            speech_bubble="Risk: 5.5x spike detected on this card.",
            store=store,
        )
        if auto_delay_sec:
            await asyncio.sleep(auto_delay_sec)

        # 5. Risk scores the transaction
        risk_res, risk_events = self.risk.evaluate_risk(
            txn_data=finance_res,
            snapshot=snapshot,
            task=task,
        )
        await self.emit_all(risk_events, store=store)
        task.context["risk_assessment"] = risk_res
        if auto_delay_sec:
            await asyncio.sleep(auto_delay_sec)

        # 6. Risk delegates to Operations Agent to prepare resolution
        await self.delegate_task(
            from_agent=AgentId.RISK,
            to_agent=AgentId.OPERATIONS,
            task=task,
            reason="Risk score 75/100 (HIGH). Prepare refund action and request human approval.",
            speech_bubble="Operations: prepare refund card for manager approval.",
            store=store,
        )
        if auto_delay_sec:
            await asyncio.sleep(auto_delay_sec)

        # 7. Operations prepares action
        approval, ops_events = self.operations.prepare_action(
            action_kind="refund_transaction",
            params={
                "txn_id": txn_id,
                "merchant": merchant,
                "amount_paise": amount_paise,
                "reason": "Customer dispute: unauthorized server debit spike",
            },
            risk_assessment=risk_res,
            task=task,
        )
        await self.emit_all(ops_events, store=store)

        if approval:
            # Task pauses waiting for human manager
            task.status = TaskStatus.WAITING_APPROVAL
            task.current_step = f"Waiting for Human Manager approval on ₹{amount_paise / 100:,.0f} refund"
            store.save_approval(approval)
            store.save_agent_task(task)
            return {
                "workflow_id": workflow_id,
                "task_id": task.id,
                "status": "WAITING_APPROVAL",
                "approval_id": approval.id,
                "risk_score": risk_res.get("risk_score"),
                "risk_level": risk_res.get("risk_level"),
                "task": task.to_dict(),
            }

        # Autonomous case (if <= ₹10k and low risk)
        exec_res, exec_events = self.operations.execute_action(
            action_kind="refund_transaction",
            params={"txn_id": txn_id, "amount_paise": amount_paise},
            store=store,
            task=task,
        )
        await self.emit_all(exec_events, store=store)
        task.status = TaskStatus.COMPLETED
        task.completed_at = utc_now_iso()
        task.result = exec_res
        store.save_agent_task(task)

        workflow.status = "completed"
        workflow.completed_at = utc_now_iso()
        store.save_workflow(workflow)

        return {
            "workflow_id": workflow_id,
            "task_id": task.id,
            "status": "COMPLETED",
            "task": task.to_dict(),
        }

    async def handle_approval_decision(
        self,
        approval_id: str,
        decision: str,  # "approve" | "reject" | "takeover"
        notes: str,
        store: Any,
    ) -> dict[str, Any]:
        """Applies human manager decision to a pending approval."""
        approval = store.get_approval(approval_id)
        if not approval:
            raise ValueError(f"Approval {approval_id} not found")

        task = store.get_agent_task(approval.task_id)
        if not task:
            raise ValueError(f"Task {approval.task_id} not found")

        decision_events = self.manager.decide_approval(approval, decision, notes)
        await self.emit_all(decision_events, store=store)
        store.save_approval(approval)

        if decision == "approve":
            # Operations Agent executes the approved action
            task.current_step = "Executing approved operation"
            exec_res, exec_events = self.operations.execute_action(
                action_kind=approval.action_kind,
                params=approval.params,
                store=store,
                task=task,
            )
            await self.emit_all(exec_events, store=store)

            # Notify Support Agent to close customer loop
            support_close = self.support.create_event(
                EventType.TASK_COMPLETED,
                f"Customer {task.context.get('customer_id', 'user')} notified: refund of ₹{approval.amount_paise / 100:,.2f} processed successfully.",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Customer notified & ticket closed!",
                metadata={"notified": True, "amount_paise": approval.amount_paise},
            )
            await self.bus.publish(support_close, store=store)

            task.status = TaskStatus.COMPLETED
            task.completed_at = utc_now_iso()
            task.result = exec_res
            store.save_agent_task(task)

            # Complete workflow
            workflow = store.get_workflow(task.workflow_id)
            if workflow:
                workflow.status = "completed"
                workflow.completed_at = utc_now_iso()
                store.save_workflow(workflow)

        elif decision == "reject":
            task.status = TaskStatus.FAILED
            task.completed_at = utc_now_iso()
            task.error = f"Rejected by Human Manager: {notes}"
            store.save_agent_task(task)

            reject_event = self.support.create_event(
                EventType.AGENT_MESSAGE,
                f"Customer informed: claim could not be processed based on manager review ({notes}).",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Dispute rejected per policy.",
                metadata={"rejected": True, "notes": notes},
            )
            await self.bus.publish(reject_event, store=store)

        elif decision == "takeover":
            task.status = TaskStatus.TAKEN_OVER
            task.current_step = "Task locked to Human Manager"
            store.save_agent_task(task)

        return {
            "approval_id": approval_id,
            "decision": decision,
            "task_status": task.status.value,
        }
