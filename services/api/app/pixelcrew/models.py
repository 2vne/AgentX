"""PixelCrew Core Domain Models & State Machine.

Transforms FinPilot into a multi-agent financial operations platform.
Every agent is a typed state machine with observable transitions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AgentId(str, Enum):
    FINANCE = "finance"
    SUPPORT = "support"
    OPERATIONS = "operations"
    SALES = "sales"
    RISK = "risk"
    HUMAN_MANAGER = "human_manager"


class AgentStatus(str, Enum):
    IDLE = "idle"
    THINKING = "thinking"
    WORKING = "working"
    INVESTIGATING = "investigating"
    COMMUNICATING = "communicating"
    WAITING_APPROVAL = "waiting_approval"
    ESCALATED = "escalated"
    COMPLETED = "completed"
    ERROR = "error"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskStatus(str, Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    ESCALATED = "escalated"
    TAKEN_OVER = "taken_over"


class EventType(str, Enum):
    TASK_CREATED = "task_created"
    TASK_STARTED = "task_started"
    TOOL_CALLED = "tool_called"
    AGENT_MESSAGE = "agent_message"
    DELEGATED = "delegated"
    APPROVAL_REQUIRED = "approval_required"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_REJECTED = "approval_rejected"
    ACTION_COMPLETED = "action_completed"
    TASK_FAILED = "task_failed"
    ESCALATED = "escalated"
    TAKEN_OVER = "taken_over"
    TASK_COMPLETED = "task_completed"


@dataclass
class AgentDefinition:
    id: AgentId
    name: str
    role_title: str
    department: str
    description: str
    autonomous_limit_paise: int  # e.g., ₹10,000 = 1,000,000 paise
    capabilities: list[str]
    color: str
    avatar_slug: str
    desk_coordinates: tuple[int, int]  # (x, y) grid coordinates in Pixel Office


AGENTS_REGISTRY: dict[AgentId, AgentDefinition] = {
    AgentId.FINANCE: AgentDefinition(
        id=AgentId.FINANCE,
        name="Finance Agent",
        role_title="Senior Financial Analyst",
        department="Finance & Planning",
        description="Analyzes ledger trends, computes variances, forecasts cashflow, and audits balances.",
        autonomous_limit_paise=500_000,  # ₹5,000
        capabilities=["cashflow_forecast", "anomaly_audit", "budget_variance", "goal_projection"],
        color="#3b82f6",  # blue
        avatar_slug="finance-bot",
        desk_coordinates=(120, 100),
    ),
    AgentId.SUPPORT: AgentDefinition(
        id=AgentId.SUPPORT,
        name="Support Agent",
        role_title="Customer Financial Care",
        department="Customer Experience",
        description="Ingests customer inquiries, verifies dispute claims, checks policy eligibility, and coordinates resolutions.",
        autonomous_limit_paise=200_000,  # ₹2,000
        capabilities=["inquiry_triage", "refund_policy_check", "ticket_delegation", "customer_update"],
        color="#10b981",  # emerald
        avatar_slug="support-bot",
        desk_coordinates=(340, 100),
    ),
    AgentId.OPERATIONS: AgentDefinition(
        id=AgentId.OPERATIONS,
        name="Operations Agent",
        role_title="Financial Operations Exec",
        department="Operations & Settlements",
        description="Executes verified transactions, applies ledger adjustments, issues refunds, and manages operational tasks.",
        autonomous_limit_paise=1_000_000,  # ₹10,000
        capabilities=["refund_execution", "transaction_adjustment", "batch_settlement", "record_verification"],
        color="#8b5cf6",  # purple
        avatar_slug="ops-bot",
        desk_coordinates=(340, 260),
    ),
    AgentId.SALES: AgentDefinition(
        id=AgentId.SALES,
        name="Sales Agent",
        role_title="Financial Growth Specialist",
        department="Commercial & Growth",
        description="Identifies spend patterns, proposes savings & tier optimization, and prepares commercial financial offers.",
        autonomous_limit_paise=100_000,  # ₹1,000
        capabilities=["spending_pattern_analysis", "opportunity_scoring", "proposal_generation"],
        color="#f59e0b",  # amber
        avatar_slug="sales-bot",
        desk_coordinates=(120, 260),
    ),
    AgentId.RISK: AgentDefinition(
        id=AgentId.RISK,
        name="Risk Agent",
        role_title="Risk & Compliance Officer",
        department="Risk & Fraud Prevention",
        description="Evaluates transaction velocity, detects duplicates and suspicious spikes, calculates risk scores, and checks policy caps.",
        autonomous_limit_paise=0,  # Always flags or advises
        capabilities=["fraud_scoring", "velocity_check", "duplicate_detection", "compliance_audit"],
        color="#ef4444",  # red
        avatar_slug="risk-bot",
        desk_coordinates=(230, 60),
    ),
    AgentId.HUMAN_MANAGER: AgentDefinition(
        id=AgentId.HUMAN_MANAGER,
        name="Human Manager",
        role_title="Finance Team Lead",
        department="Management",
        description="Final authority on high-value operations, escalations, policy overrides, and manual takeover.",
        autonomous_limit_paise=100_000_000,  # ₹1,000,000
        capabilities=["override_approval", "manual_takeover", "policy_exception", "strategy_review"],
        color="#ec4899",  # pink
        avatar_slug="manager-avatar",
        desk_coordinates=(230, 360),
    ),
}


@dataclass
class AgentState:
    agent_id: AgentId
    status: AgentStatus = AgentStatus.IDLE
    current_task_id: str | None = None
    target_agent_id: AgentId | None = None  # Who they are communicating with
    speech_bubble: str | None = None
    position: tuple[int, int] = (0, 0)
    target_position: tuple[int, int] | None = None
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id.value,
            "status": self.status.value,
            "current_task_id": self.current_task_id,
            "target_agent_id": self.target_agent_id.value if self.target_agent_id else None,
            "speech_bubble": self.speech_bubble,
            "position": list(self.position),
            "target_position": list(self.target_position) if self.target_position else None,
            "updated_at": self.updated_at,
        }


@dataclass
class AgentTask:
    id: str
    workflow_id: str
    title: str
    description: str
    assigned_agent: AgentId
    source_agent: AgentId
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.NEW
    current_step: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    retry_count: int = 0
    max_retries: int = 3
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    completed_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["assigned_agent"] = self.assigned_agent.value
        d["source_agent"] = self.source_agent.value
        d["priority"] = self.priority.value
        d["status"] = self.status.value
        return d


@dataclass
class AgentEvent:
    id: str
    timestamp: str
    agent_id: AgentId
    type: EventType
    message: str
    task_id: str | None = None
    workflow_id: str | None = None
    speech_bubble: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["agent_id"] = self.agent_id.value
        d["type"] = self.type.value
        return d


@dataclass
class AgentApproval:
    id: str
    task_id: str
    workflow_id: str
    requested_by_agent: AgentId
    action_kind: str
    amount_paise: int
    reason: str
    risk_level: str = "medium"  # low, medium, high, critical
    policy_limit_paise: int = 1_000_000  # Default ₹10,000 threshold
    status: str = "pending"  # pending, approved, rejected, taken_over
    params: dict[str, Any] = field(default_factory=dict)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now_iso)
    decided_at: str | None = None
    decided_by: str | None = None
    decision_notes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["requested_by_agent"] = self.requested_by_agent.value
        return d


@dataclass
class Workflow:
    id: str
    title: str
    description: str
    status: str = "active"  # active, completed, failed, escalated
    created_at: str = field(default_factory=utc_now_iso)
    completed_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
