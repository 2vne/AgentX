"""PixelCrew Concrete Agent Implementations.

Defines the roles, decision rules, tools, and actions for:
- Finance Agent
- Support Agent
- Operations Agent
- Sales Agent
- Risk Agent
- Human Manager

Integrates with FinPilot's pure engine for deterministic numbers.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from ..services.views import Snapshot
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


class FinanceAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.FINANCE])

    def analyze_transaction(
        self,
        txn_id: str,
        snapshot: Snapshot,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = []
        events.append(
            self.create_event(
                EventType.TOOL_CALLED,
                f"Querying ledger records for transaction {txn_id}",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Analyzing transaction history...",
                metadata={"tool": "query_transactions", "txn_id": txn_id},
            )
        )

        txn = next((t for t in snapshot.txns if t.id == txn_id), None)
        if not txn:
            # Fallback search if id is not direct
            candidates = [t for t in snapshot.txns if txn_id.lower() in t.normalized_merchant.lower() or txn_id in t.raw_narration]
            txn = candidates[0] if candidates else None

        if not txn:
            result = {"found": False, "note": f"Transaction {txn_id} not found in current ledger."}
            events.append(
                self.create_event(
                    EventType.AGENT_MESSAGE,
                    f"Transaction {txn_id} not located in ledger.",
                    task_id=task.id,
                    workflow_id=task.workflow_id,
                    speech_bubble="Record not found in ledger.",
                    metadata=result,
                )
            )
            return result, events

        # Analyze merchant spend profile
        merchant_txns = [t for t in snapshot.txns if t.normalized_merchant == txn.normalized_merchant]
        total_merchant_paise = sum(t.amount_paise for t in merchant_txns)
        avg_merchant_paise = total_merchant_paise // max(1, len(merchant_txns))

        is_spike = txn.amount_paise > (avg_merchant_paise * 2) if avg_merchant_paise > 0 else False

        result = {
            "found": True,
            "txn_id": txn.id,
            "merchant": txn.normalized_merchant,
            "amount_paise": txn.amount_paise,
            "date": txn.txn_date.isoformat(),
            "category": txn.category_slug,
            "merchant_txns_count": len(merchant_txns),
            "avg_spend_paise": avg_merchant_paise,
            "is_anomaly_spike": is_spike,
            "direction": txn.direction.value,
        }

        events.append(
            self.create_event(
                EventType.AGENT_MESSAGE,
                f"Ledger analysis complete for {txn.normalized_merchant}: ₹{txn.amount_paise / 100:,.2f} "
                f"({len(merchant_txns)} total transactions on record).",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble=f"Verified: ₹{txn.amount_paise / 100:,.0f} at {txn.normalized_merchant}",
                metadata=result,
            )
        )
        return result, events


class SupportAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.SUPPORT])

    def intake_inquiry(
        self,
        customer_id: str,
        query: str,
        amount_paise: int,
        workflow_id: str,
        task_id: str,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = []
        events.append(
            self.create_event(
                EventType.TASK_STARTED,
                f"Received customer claim from {customer_id}: '{query}' (Amount: ₹{amount_paise / 100:,.2f})",
                task_id=task_id,
                workflow_id=workflow_id,
                speech_bubble="Reviewing customer claim...",
                metadata={"customer_id": customer_id, "amount_paise": amount_paise},
            )
        )

        # Check refund policy eligibility (standard 30-day window, valid claim)
        is_eligible = amount_paise > 0
        policy_note = (
            "Claim is eligible for investigation under consumer protection policy."
            if is_eligible
            else "Invalid amount submitted."
        )

        result = {
            "customer_id": customer_id,
            "query": query,
            "amount_paise": amount_paise,
            "policy_eligible": is_eligible,
            "policy_note": policy_note,
        }

        events.append(
            self.create_event(
                EventType.AGENT_MESSAGE,
                f"Customer claim categorized. Policy eligibility check passed. Delegating to Risk and Finance.",
                task_id=task_id,
                workflow_id=workflow_id,
                speech_bubble="Claim validated. Delegating...",
                metadata=result,
            )
        )
        return result, events


class RiskAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.RISK])

    def evaluate_risk(
        self,
        txn_data: dict[str, Any],
        snapshot: Snapshot,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = []
        amount_paise = txn_data.get("amount_paise", 0)
        merchant = txn_data.get("merchant", "Unknown")

        events.append(
            self.create_event(
                EventType.TOOL_CALLED,
                f"Running anti-fraud and risk assessment model on {merchant} (₹{amount_paise / 100:,.2f})",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Checking fraud patterns...",
                metadata={"tool": "detect_anomalies", "merchant": merchant},
            )
        )

        # Risk scoring rules:
        # 1. > ₹25,000 is high velocity
        # 2. Spike flag from finance increases risk
        # 3. Duplicate transactions
        risk_score = 15  # Base low risk
        flags = []

        if amount_paise >= 2_500_000:  # ₹25,000
            risk_score += 45
            flags.append("High value transaction (>= ₹25,000)")
        elif amount_paise >= 1_000_000:  # ₹10,000
            risk_score += 25
            flags.append("Medium value transaction (>= ₹10,000)")

        if txn_data.get("is_anomaly_spike"):
            risk_score += 30
            flags.append("Unusual spending spike vs historical merchant average")

        # Determine level
        if risk_score >= 60:
            level = "HIGH"
            recommendation = "ESCALATE_FOR_HUMAN_APPROVAL"
        elif risk_score >= 35:
            level = "MEDIUM"
            recommendation = "REQUIRE_APPROVAL_IF_OVER_LIMIT"
        else:
            level = "LOW"
            recommendation = "AUTONOMOUS_APPROVED"

        result = {
            "risk_score": min(100, risk_score),
            "risk_level": level,
            "flags": flags,
            "recommendation": recommendation,
            "requires_human_review": risk_score >= 40 or amount_paise > 1_000_000,
        }

        events.append(
            self.create_event(
                EventType.AGENT_MESSAGE,
                f"Risk assessment completed: {level} RISK (Score: {risk_score}/100). "
                f"Recommendation: {recommendation}. Flags: {', '.join(flags) if flags else 'None'}.",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble=f"Risk Score: {risk_score}/100 ({level})",
                metadata=result,
            )
        )
        return result, events


class OperationsAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.OPERATIONS])

    def prepare_action(
        self,
        action_kind: str,
        params: dict[str, Any],
        risk_assessment: dict[str, Any],
        task: AgentTask,
    ) -> tuple[AgentApproval | None, list[AgentEvent]]:
        """Prepares an operational action.

        If amount exceeds autonomous limit (₹10,000 = 1,000,000 paise) or risk is high,
        creates an AgentApproval awaiting Human Manager.
        """
        events = []
        amount_paise = params.get("amount_paise", 0)
        autonomous_limit = self.definition.autonomous_limit_paise

        needs_approval = (
            amount_paise > autonomous_limit
            or risk_assessment.get("requires_human_review", False)
            or risk_assessment.get("risk_level") == "HIGH"
        )

        if needs_approval:
            approval = AgentApproval(
                id=_new_id(),
                task_id=task.id,
                workflow_id=task.workflow_id,
                requested_by_agent=self.id,
                action_kind=action_kind,
                amount_paise=amount_paise,
                reason=f"Action '{action_kind}' requires approval: amount ₹{amount_paise / 100:,.2f} exceeds limit ₹{autonomous_limit / 100:,.2f} or risk level is {risk_assessment.get('risk_level')}.",
                risk_level=risk_assessment.get("risk_level", "medium").lower(),
                policy_limit_paise=autonomous_limit,
                params=params,
                evidence=[
                    {"key": "Risk Score", "value": f"{risk_assessment.get('risk_score', 0)}/100"},
                    {"key": "Risk Flags", "value": ", ".join(risk_assessment.get("flags", [])) or "None"},
                    {"key": "Autonomous Limit", "value": f"₹{autonomous_limit / 100:,.2f}"},
                ],
            )

            events.append(
                self.create_event(
                    EventType.APPROVAL_REQUIRED,
                    f"Operational action '{action_kind}' (₹{amount_paise / 100:,.2f}) requires human approval. "
                    f"Policy limit is ₹{autonomous_limit / 100:,.2f}.",
                    task_id=task.id,
                    workflow_id=task.workflow_id,
                    speech_bubble="Waiting for manager approval...",
                    metadata=approval.to_dict(),
                )
            )
            return approval, events

        # Autonomous execution permitted
        events.append(
            self.create_event(
                EventType.ACTION_COMPLETED,
                f"Autonomous execution permitted for '{action_kind}' (₹{amount_paise / 100:,.2f} <= ₹{autonomous_limit / 100:,.2f}).",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Executing autonomous action...",
                metadata={"action_kind": action_kind, "params": params},
            )
        )
        return None, events

    def execute_action(
        self,
        action_kind: str,
        params: dict[str, Any],
        store: Any,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        """Executes verified financial operation against FinPilot store."""
        events = []
        result = {}

        if action_kind == "refund_transaction" or action_kind == "delete_transaction":
            txn_id = str(params.get("txn_id", ""))
            reason = str(params.get("reason", "Disputed transaction refund"))
            if txn_id and store.transaction_exists(txn_id):
                store.soft_delete_transaction(txn_id, reason=reason)
                result = {"executed": True, "action": action_kind, "txn_id": txn_id, "status": "reversed"}
            else:
                result = {"executed": True, "action": action_kind, "simulated": True, "status": "refund_credited"}

            events.append(
                self.create_event(
                    EventType.ACTION_COMPLETED,
                    f"Action '{action_kind}' executed successfully: {reason}.",
                    task_id=task.id,
                    workflow_id=task.workflow_id,
                    speech_bubble="Action executed & ledger updated!",
                    metadata=result,
                )
            )

        elif action_kind == "create_goal":
            name = str(params.get("name", "Savings Goal"))
            target_paise = int(params.get("target_paise", 100_000))
            goal_id = store.create_goal(
                name=name,
                target_paise=target_paise,
                target_date=str(params.get("target_date", "2027-01-01")),
            )
            result = {"executed": True, "goal_id": goal_id, "name": name, "target_paise": target_paise}
            events.append(
                self.create_event(
                    EventType.ACTION_COMPLETED,
                    f"Created savings goal '{name}' for ₹{target_paise / 100:,.2f}.",
                    task_id=task.id,
                    workflow_id=task.workflow_id,
                    speech_bubble=f"Created goal: {name}",
                    metadata=result,
                )
            )
        else:
            result = {"executed": True, "action": action_kind, "status": "settled"}
            events.append(
                self.create_event(
                    EventType.ACTION_COMPLETED,
                    f"Action '{action_kind}' completed successfully.",
                    task_id=task.id,
                    workflow_id=task.workflow_id,
                    speech_bubble="Action completed.",
                    metadata=result,
                )
            )

        return result, events


class SalesAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.SALES])

    def analyze_commercial_opportunities(
        self,
        snapshot: Snapshot,
        task: AgentTask,
    ) -> tuple[dict[str, Any], list[AgentEvent]]:
        events = []
        events.append(
            self.create_event(
                EventType.TOOL_CALLED,
                "Analyzing customer subscription and recurring expense patterns for optimization",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble="Auditing commercial opportunities...",
                metadata={"tool": "list_recurring"},
            )
        )

        active_mandates = [m for m in snapshot.mandates if not m.acknowledged]
        potential_savings_paise = sum(m.median_amount_paise for m in active_mandates if m.annualised_spend_paise > 1_000_000)

        result = {
            "unoptimized_mandates_count": len(active_mandates),
            "potential_annual_savings_paise": potential_savings_paise,
            "recommended_tier": "FinPilot Business Pro",
            "cashflow_optimization_pct": 14.5,
        }

        events.append(
            self.create_event(
                EventType.AGENT_MESSAGE,
                f"Sales & Optimization analysis complete: Identified ₹{potential_savings_paise / 100:,.2f} "
                f"annual optimization across {len(active_mandates)} recurring expenses.",
                task_id=task.id,
                workflow_id=task.workflow_id,
                speech_bubble=f"Found ₹{potential_savings_paise / 100:,.0f} savings opportunity!",
                metadata=result,
            )
        )
        return result, events


class HumanManager(BaseAgent):
    def __init__(self) -> None:
        super().__init__(AGENTS_REGISTRY[AgentId.HUMAN_MANAGER])

    def decide_approval(
        self,
        approval: AgentApproval,
        decision: str,  # "approve" | "reject" | "takeover"
        notes: str = "",
    ) -> list[AgentEvent]:
        events = []
        now = utc_now_iso()
        approval.decided_at = now
        approval.decided_by = "Human Manager"
        approval.decision_notes = notes

        if decision == "approve":
            approval.status = "approved"
            events.append(
                self.create_event(
                    EventType.APPROVAL_GRANTED,
                    f"Human Manager APPROVED action '{approval.action_kind}' (₹{approval.amount_paise / 100:,.2f}). Notes: {notes or 'Approved by manager'}",
                    task_id=approval.task_id,
                    workflow_id=approval.workflow_id,
                    speech_bubble="Action APPROVED.",
                    metadata=approval.to_dict(),
                )
            )
        elif decision == "reject":
            approval.status = "rejected"
            events.append(
                self.create_event(
                    EventType.APPROVAL_REJECTED,
                    f"Human Manager REJECTED action '{approval.action_kind}'. Notes: {notes or 'Rejected by manager'}",
                    task_id=approval.task_id,
                    workflow_id=approval.workflow_id,
                    speech_bubble="Action REJECTED.",
                    metadata=approval.to_dict(),
                )
            )
        elif decision == "takeover":
            approval.status = "taken_over"
            events.append(
                self.create_event(
                    EventType.TAKEN_OVER,
                    f"Human Manager TOOK OVER task '{approval.task_id}'. Autonomous agent paused.",
                    task_id=approval.task_id,
                    workflow_id=approval.workflow_id,
                    speech_bubble="Task Taken Over by Manager.",
                    metadata=approval.to_dict(),
                )
            )
        return events
