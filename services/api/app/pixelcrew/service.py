"""PixelCrew Service orchestrator singleton.

Integrates the EventBus, WorkflowEngine, and FinPilot store.
"""

from __future__ import annotations

from .engine import WorkflowEngine
from .event_bus import event_bus

engine = WorkflowEngine(event_bus=event_bus)


def get_workflow_engine() -> WorkflowEngine:
    return engine


def get_event_bus():
    return event_bus
