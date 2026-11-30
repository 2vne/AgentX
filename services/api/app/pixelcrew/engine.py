"""PixelCrew Multi-Agent Workflow Engine for Autonomous Selling.

Orchestrates multi-agent execution across the 5 specialized autonomous agents:
Negotiation Agent → Inventory Agent → Pricing Agent → Security & Policy Agent → Negotiation Agent → Analytics Agent
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from .agents import (
    AnalyticsAgent,
    InventoryAgent,
    NegotiationAgent,
    PricingAgent,
    SecurityAgent,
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
        self.negotiation = NegotiationAgent()
        self.pricing = PricingAgent()
        self.inventory = InventoryAgent()
        self.security = SecurityAgent()
        self.analytics = AnalyticsAgent()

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
            message=f"{AGENTS_REGISTRY[from_agent].name} coordinated with {AGENTS_REGISTRY[to_agent].name}: {reason}",
            task_id=task.id,
            workflow_id=task.workflow_id,
            speech_bubble=speech_bubble or f"Checking with {AGENTS_REGISTRY[to_agent].name}...",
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

    async def run_scenario_negotiation(
        self,
        *,
        buyer_id: str = "agent_buyer_techcorp",
        product_name: str = "Business Laptop Pro",
        quantity: int = 10,
        offered_unit_paise: int = 4_000_000,  # ₹40,000
        cost_unit_paise: int = 3_500_000,     # ₹35,000
        base_unit_paise: int = 5_000_000,     # ₹50,000
        floor_unit_paise: int = 4_250_000,    # ₹42,500
        store: Any = None,
        auto_delay_sec: float = 0.8,
    ) -> Workflow:
        """Runs the canonical autonomous multi-agent selling negotiation scenario:
        1. Negotiation Agent receives buyer offer (e.g. 10 Laptops at ₹40,000 each).
        2. Inventory Agent checks stock (Confirms 10 laptops available).
        3. Pricing Agent evaluates profitability (Checks ₹40,000 against minimum acceptable price).
        4. Security Agent validates request (Ensures no prompt injection or policy breach).
        5. Negotiation Agent sends a counteroffer (Uses verified pricing and inventory info).
        6. Analytics Agent updates metrics (Records negotiation round, discount, and conversion probability).
        """
        workflow_id = f"wf_{_new_id()}"
        total_offered_paise = offered_unit_paise * quantity
        total_floor_paise = floor_unit_paise * quantity
        counter_unit_paise = 4_400_000  # ₹44,000
        total_counter_paise = counter_unit_paise * quantity

        wf = Workflow(
            id=workflow_id,
            title=f"Negotiation: {quantity}x {product_name} with {buyer_id}",
            description=f"Buyer offer: ₹{offered_unit_paise/100:,.0f}/unit. Counteroffer: ₹{counter_unit_paise/100:,.0f}/unit.",
            status="active",
        )
        if store:
            store.save_workflow(wf)

        task = AgentTask(
            id=f"task_{_new_id()}",
            workflow_id=workflow_id,
            title=f"B2B Order Negotiation: {quantity}x {product_name}",
            description=f"Buyer {buyer_id} offered ₹{offered_unit_paise/100:,.0f} per unit for {quantity} units.",
            assigned_agent=AgentId.NEGOTIATION,
            source_agent=AgentId.NEGOTIATION,
            priority=TaskPriority.HIGH,
            status=TaskStatus.IN_PROGRESS,
            current_step="Step 1: Negotiation Agent Intake",
        )
        if store:
            store.save_agent_task(task)

        # -------------------------------------------------------------
        # Step 1: Negotiation Agent becomes active
        # -------------------------------------------------------------
        _, evs = self.negotiation.receive_offer(
            buyer_id=buyer_id,
            items_summary=f"{quantity}x {product_name}",
            offered_total_paise=total_offered_paise,
            task=task,
        )
        await self.emit_all(evs, store=store)
        await asyncio.sleep(auto_delay_sec)

        # -------------------------------------------------------------
        # Step 2: Delegate to Inventory Agent to check stock
        # -------------------------------------------------------------
        await self.delegate_task(
            from_agent=AgentId.NEGOTIATION,
            to_agent=AgentId.INVENTORY,
            task=task,
            reason=f"Verify warehouse availability for {quantity} units of {product_name}",
            speech_bubble="Requesting stock verification from Inventory Agent...",
            store=store,
        )
        await asyncio.sleep(auto_delay_sec)

        _, inv_evs = self.inventory.check_availability(
            items=[{"product_id": "laptop-pro-1", "name": product_name, "quantity": quantity}],
            task=task,
        )
        await self.emit_all(inv_evs, store=store)
        await asyncio.sleep(auto_delay_sec)

        # -------------------------------------------------------------
        # Step 3: Delegate to Pricing Agent to evaluate profitability
        # -------------------------------------------------------------
        await self.delegate_task(
            from_agent=AgentId.INVENTORY,
            to_agent=AgentId.PRICING,
            task=task,
            reason=f"Calculate profitability: offered ₹{offered_unit_paise/100:,.0f} vs floor ₹{floor_unit_paise/100:,.0f}",
            speech_bubble="Stock confirmed. Routing to Pricing Agent for margin calculation...",
            store=store,
        )
        await asyncio.sleep(auto_delay_sec)

        _, price_evs = self.pricing.evaluate_pricing(
            cost_paise=cost_unit_paise * quantity,
            base_paise=base_unit_paise * quantity,
            offered_paise=total_offered_paise,
            floor_paise=total_floor_paise,
            task=task,
        )
        await self.emit_all(price_evs, store=store)
        await asyncio.sleep(auto_delay_sec)

        # -------------------------------------------------------------
        # Step 4: Security Agent validates the request
        # -------------------------------------------------------------
        await self.delegate_task(
            from_agent=AgentId.PRICING,
            to_agent=AgentId.SECURITY,
            task=task,
            reason="Validate buyer request for prompt injection and policy compliance",
            speech_bubble="Checking security rules and business policy constraints...",
            store=store,
        )
        await asyncio.sleep(auto_delay_sec)

        _, sec_evs = self.security.validate_safety(
            buyer_message=f"We need {quantity} units of {product_name} at ₹{offered_unit_paise/100:,.0f}. Please confirm immediately.",
            task=task,
        )
        await self.emit_all(sec_evs, store=store)
        await asyncio.sleep(auto_delay_sec)

        # -------------------------------------------------------------
        # Step 5: Negotiation Agent sends counteroffer
        # -------------------------------------------------------------
        await self.delegate_task(
            from_agent=AgentId.SECURITY,
            to_agent=AgentId.NEGOTIATION,
            task=task,
            reason=f"Terms cleared. Propose counteroffer of ₹{counter_unit_paise/100:,.0f}/unit (₹{total_counter_paise/100:,.0f} total).",
            speech_bubble="Generating policy-compliant counteroffer...",
            store=store,
        )
        await asyncio.sleep(auto_delay_sec)

        _, counter_evs = self.negotiation.formulate_counteroffer(
            counter_total_paise=total_counter_paise,
            reason=f"We can offer a volume-discounted price of ₹{counter_unit_paise/100:,.0f}/unit for {quantity} units.",
            task=task,
        )
        await self.emit_all(counter_evs, store=store)
        await asyncio.sleep(auto_delay_sec)

        # -------------------------------------------------------------
        # Step 6: Analytics Agent updates metrics
        # -------------------------------------------------------------
        await self.delegate_task(
            from_agent=AgentId.NEGOTIATION,
            to_agent=AgentId.ANALYTICS,
            task=task,
            reason="Log negotiation round outcomes, discount variance, and deal probability",
            speech_bubble="Handing off to Analytics Agent for metrics logging...",
            store=store,
        )
        await asyncio.sleep(auto_delay_sec)

        profit_paise = total_counter_paise - (cost_unit_paise * quantity)
        _, analytics_evs = self.analytics.record_metrics(
            round_num=1,
            status="COUNTEROFFER",
            profit_paise=profit_paise,
            task=task,
        )
        await self.emit_all(analytics_evs, store=store)

        task.status = TaskStatus.COMPLETED
        task.current_step = "Completed: Counteroffer dispatched and metrics recorded"
        task.completed_at = utc_now_iso()
        if store:
            store.save_agent_task(task)

        wf.status = "completed"
        wf.completed_at = utc_now_iso()
        if store:
            store.save_workflow(wf)

        return wf

    async def handle_approval_decision(
        self,
        *,
        approval_id: str,
        decision: str,
        notes: str = "",
        store: Any = None,
    ) -> dict[str, Any]:
        """Handles human manager decision on high-value escalations."""
        if not store:
            raise ValueError("Store required")
        approval = store.get_approval(approval_id)
        if not approval:
            raise ValueError(f"Approval {approval_id} not found")

        approval.status = "approved" if decision == "approve" else ("rejected" if decision == "reject" else "taken_over")
        approval.decided_at = utc_now_iso()
        approval.decided_by = "Human Operator"
        approval.decision_notes = notes
        store.save_approval(approval)

        event_type = EventType.APPROVAL_GRANTED if decision == "approve" else EventType.APPROVAL_REJECTED
        event = AgentEvent(
            id=_new_id(),
            timestamp=utc_now_iso(),
            agent_id=AgentId.SECURITY,
            type=event_type,
            message=f"Human operator {decision.upper()} approval '{approval.action_kind}': {notes}",
            task_id=approval.task_id,
            workflow_id=approval.workflow_id,
            speech_bubble=f"Approval status updated: {decision.upper()}",
            metadata={"approval_id": approval_id, "decision": decision},
        )
        await self.bus.publish(event, store=store)
        return {"status": approval.status, "approval_id": approval_id}
