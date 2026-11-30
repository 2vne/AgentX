"""PixelCrew Core Domain Models & State Machine.

Transforms the Operations Floor into a 5-agent autonomous selling system:
1. Negotiation Agent (Customer interaction)
2. Pricing Agent (Pricing decisions)
3. Inventory Agent (Stock management)
4. Security & Policy Agent (Protection)
5. Analytics Agent (Performance monitoring)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AgentId(str, Enum):
    NEGOTIATION = "negotiation"
    PRICING = "pricing"
    INVENTORY = "inventory"
    SECURITY = "security"
    ANALYTICS = "analytics"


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
    autonomous_limit_paise: int  # e.g., ₹50,000 = 5,000,000 paise
    capabilities: list[str]
    color: str
    avatar_slug: str
    desk_coordinates: tuple[int, int]  # (x, y) grid coordinates in Pixel Office


AGENTS_REGISTRY: dict[AgentId, AgentDefinition] = {
    AgentId.NEGOTIATION: AgentDefinition(
        id=AgentId.NEGOTIATION,
        name="Negotiation Agent",
        role_title="Chief Commercial Agent",
        department="Customer Interaction",
        description="Communicates with buyer agents, understands offers, makes counteroffers, and closes profitable deals.",
        autonomous_limit_paise=5_000_000,  # ₹50,000
        capabilities=["buyer_communication", "counteroffer_generation", "deal_closure", "deadlock_recovery"],
        color="#3b82f6",  # blue
        avatar_slug="negotiation-bot",
        desk_coordinates=(215, 395),
    ),
    AgentId.PRICING: AgentDefinition(
        id=AgentId.PRICING,
        name="Pricing Agent",
        role_title="Pricing & Margin Specialist",
        department="Pricing Decisions",
        description="Evaluates proposed prices, calculates profit margins, validates volume discounts, and enforces non-negotiable floor prices.",
        autonomous_limit_paise=10_000_000,  # ₹100,000
        capabilities=["floor_price_calculation", "margin_enforcement", "volume_discounting", "bundle_pricing"],
        color="#10b981",  # emerald
        avatar_slug="pricing-bot",
        desk_coordinates=(135, 395),
    ),
    AgentId.INVENTORY: AgentDefinition(
        id=AgentId.INVENTORY,
        name="Inventory Agent",
        role_title="Stock & Reservation Controller",
        department="Stock Management",
        description="Checks product availability, manages atomic stock reservations for active negotiations, and prevents overselling.",
        autonomous_limit_paise=20_000_000,  # ₹200,000
        capabilities=["stock_availability_check", "atomic_reservation", "inventory_deduction", "backorder_prevention"],
        color="#f59e0b",  # amber
        avatar_slug="inventory-bot",
        desk_coordinates=(215, 475),
    ),
    AgentId.SECURITY: AgentDefinition(
        id=AgentId.SECURITY,
        name="Security & Policy Agent",
        role_title="Defense & Policy Gatekeeper",
        department="Protection",
        description="Checks buyer messages for manipulation attempts, prompt injection, and ensures proposed actions follow seller policies.",
        autonomous_limit_paise=0,  # Security gatekeeper
        capabilities=["prompt_injection_defense", "adversarial_detection", "policy_validation", "manipulation_neutralization"],
        color="#ef4444",  # red
        avatar_slug="security-bot",
        desk_coordinates=(620, 155),
    ),
    AgentId.ANALYTICS: AgentDefinition(
        id=AgentId.ANALYTICS,
        name="Analytics Agent",
        role_title="Commerce & Metrics Tracker",
        department="Performance Monitoring",
        description="Tracks negotiation outcomes, deal conversion, discounts, and seller profit performance across all sessions.",
        autonomous_limit_paise=0,  # Monitoring only
        capabilities=["deal_metrics_tracking", "discount_variance_analysis", "conversion_reporting", "audit_logging"],
        color="#8b5cf6",  # purple
        avatar_slug="analytics-bot",
        desk_coordinates=(645, 390),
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
    policy_limit_paise: int = 5_000_000  # Default ₹50,000 threshold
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
