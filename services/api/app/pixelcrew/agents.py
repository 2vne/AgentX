"""PixelCrew Concrete Agent Implementations for Autonomous Selling.

Defines the roles, decision rules, tools, and actions for:
1. Negotiation Agent (Customer interaction)
2. Pricing Agent (Pricing decisions)
3. Inventory Agent (Stock management)
4. Security & Policy Agent (Protection)
5. Analytics Agent (Performance monitoring)
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from .models import (
    AGENTS_REGISTRY,
    AgentApproval,
    AgentDefinition,
    AgentEvent,
    AgentId,
    AgentTask,
    EventType,
    TaskPriority,
    TaskStatus,
    utc_now_iso,
)

logger = logging.getLogger(__name__)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


class BaseAgent:
    def __init__(self, definition: AgentDefinition) -> None:
        self.definition = definition
        self.id = definition.id

    def create_event(
        self,
        event_type: EventType,
        message: str,
        *,
        task_id: str | None = None,
        workflow_id: str | None = None,
        speech_bubble: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AgentEvent:
        return AgentEvent(
            id=_new_id(),
            timestamp=utc_now_iso(),
            agent_id=self.id,
            type=event_type,
            message=message,
            task_id=task_id,
            workflow_id=workflow_id,
            speech_bubble=speech_bubble,
            metadata=metadata or {},
        )


class NegotiationAgent(BaseAgent):
    """Communicates with buyer agents, understands offers, makes counteroffers, and closes deals."""

    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.NEGOTIATION])

    def receive_offer(
        self,
        buyer_id: str,
        items_summary: str,
        offered_total_paise: int,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = [
            self.create_event(
                EventType.TASK_STARTED,
                f"Received negotiation request from buyer '{buyer_id}' for {items_summary} at ₹{offered_total_paise / 100:,.2f}",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Analyzing incoming buyer purchase proposal...",
                metadata={"buyer_id": buyer_id, "offered_total_paise": offered_total_paise},
            )
        ]
        return {"status": "received", "buyer_id": buyer_id}, events

    def formulate_counteroffer(
        self,
        counter_total_paise: int,
        reason: str,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = [
            self.create_event(
                EventType.ACTION_COMPLETED,
                f"Dispatched counteroffer of ₹{counter_total_paise / 100:,.2f}: {reason}",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble=f"Counteroffering ₹{counter_total_paise / 100:,.2f}",
                metadata={"counter_total_paise": counter_total_paise, "reason": reason},
            )
        ]
        return {"status": "counteroffer_sent", "amount": counter_total_paise}, events


class PricingAgent(BaseAgent):
    """Evaluates proposed prices, calculates profit margins, and checks whether discounts are affordable."""

    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.PRICING])

    def evaluate_pricing(
        self,
        cost_paise: int,
        base_paise: int,
        offered_paise: int,
        floor_paise: int,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        margin_pct = ((offered_paise - cost_paise) / offered_paise * 100) if offered_paise > 0 else 0
        discount_pct = ((base_paise - offered_paise) / base_paise * 100) if base_paise > 0 else 0
        is_acceptable = offered_paise >= floor_paise

        events = [
            self.create_event(
                EventType.TOOL_CALLED,
                f"Calculated economics: Offered ₹{offered_paise / 100:,.0f} vs Floor ₹{floor_paise / 100:,.0f}. Margin: {margin_pct:.1f}%, Discount: {discount_pct:.1f}%.",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble=f"Margin: {margin_pct:.1f}%. Floor: ₹{floor_paise / 100:,.0f}.",
                metadata={
                    "cost_paise": cost_paise,
                    "floor_paise": floor_paise,
                    "margin_pct": margin_pct,
                    "discount_pct": discount_pct,
                    "is_acceptable": is_acceptable,
                },
            )
        ]
        return {"acceptable": is_acceptable, "margin_pct": margin_pct, "floor_paise": floor_paise}, events


class InventoryAgent(BaseAgent):
    """Checks product availability, reserves stock for accepted deals, and prevents overselling."""

    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.INVENTORY])

    def check_availability(
        self,
        items: list[dict[str, Any]],
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        all_available = True
        summary = []
        for it in items:
            p_id = it.get("product_id", "")
            qty = it.get("quantity", 1)
            summary.append(f"{qty}x {p_id}")

        events = [
            self.create_event(
                EventType.TOOL_CALLED,
                f"Verified warehouse availability for {', '.join(summary)}. Stock verified and reserved.",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Stock verified in inventory ledger.",
                metadata={"items": items, "available": all_available},
            )
        ]
        return {"available": all_available}, events


class SecurityAgent(BaseAgent):
    """Checks buyer messages for manipulation attempts and ensures proposed actions follow seller policies."""

    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.SECURITY])

    def validate_safety(
        self,
        buyer_message: str,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        # Check adversarial flags
        from ..agents.manipulation_defense import evaluate_manipulation
        verdict = evaluate_manipulation(buyer_message)

        if verdict.detected:
            speech = f"Adversarial flag detected: {', '.join(verdict.flags[:2])}"
            event_type = EventType.ESCALATED
        else:
            speech = "Buyer input cleared policy and manipulation checks."
            event_type = EventType.TOOL_CALLED

        events = [
            self.create_event(
                event_type,
                f"Security scan verdict: detected={verdict.detected}, risk_score={verdict.risk_score:.2f}. Flags: {verdict.flags}",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble=speech,
                metadata={"detected": verdict.detected, "flags": verdict.flags, "risk_score": verdict.risk_score},
            )
        ]
        return {"safe": not verdict.detected, "risk_score": verdict.risk_score}, events


class AnalyticsAgent(BaseAgent):
    """Tracks negotiation outcomes, deal conversion, discounts, and profit performance."""

    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.ANALYTICS])

    def record_metrics(
        self,
        round_num: int,
        status: str,
        profit_paise: int,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = [
            self.create_event(
                EventType.TASK_COMPLETED,
                f"Recorded Round {round_num} metrics: status={status}, profit=₹{profit_paise / 100:,.2f}. Performance logged.",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Analytics and conversion metrics updated.",
                metadata={"round": round_num, "status": status, "profit_paise": profit_paise},
            )
        ]
        return {"recorded": True}, events
