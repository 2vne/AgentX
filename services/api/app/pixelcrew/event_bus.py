"""PixelCrew Real-Time Event Bus & Streaming Hub.

Provides in-memory pub-sub for server-sent events (SSE) and persists
every agent action to the SQLite store for historical replay and audit trails.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import deque
from typing import Any, AsyncIterator

from .models import AgentEvent, AgentId, AgentState, AgentStatus, EventType

logger = logging.getLogger(__name__)


class EventBus:
    """Central event distribution and state cache for the PixelCrew team."""

    def __init__(self, max_history: int = 1000) -> None:
        self._subscribers: set[asyncio.Queue[AgentEvent]] = set()
        self._history: deque[AgentEvent] = deque(maxlen=max_history)
        self._lock = asyncio.Lock()
        # Initialize default agent states
        from .models import AGENTS_REGISTRY

        self.agent_states: dict[AgentId, AgentState] = {
            agent_id: AgentState(
                agent_id=agent_id,
                status=AgentStatus.IDLE,
                position=defn.desk_coordinates,
            )
            for agent_id, defn in AGENTS_REGISTRY.items()
        }

    async def subscribe(self) -> asyncio.Queue[AgentEvent]:
        queue: asyncio.Queue[AgentEvent] = asyncio.Queue(maxsize=200)
        async with self._lock:
            self._subscribers.add(queue)
        logger.debug("New subscriber attached. Total: %d", len(self._subscribers))
        return queue

    async def unsubscribe(self, queue: asyncio.Queue[AgentEvent]) -> None:
        async with self._lock:
            self._subscribers.discard(queue)
        logger.debug("Subscriber detached. Total: %d", len(self._subscribers))

    async def publish(self, event: AgentEvent, store: Any = None) -> None:
        """Publish an event to all subscribers, update agent state, and persist."""
        async with self._lock:
            self._history.append(event)
            self._update_agent_state_from_event(event)

            # Persist to SQLite if store is provided
            if store is not None:
                try:
                    store.record_agent_event(event)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Failed to persist agent event to store: %s", exc)

            # Broadcast to active queues
            dead_queues = []
            for queue in self._subscribers:
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:
                    # Drop old item if subscriber is lagging
                    try:
                        queue.get_nowait()
                        queue.put_nowait(event)
                    except Exception:
                        dead_queues.append(queue)
                except Exception:
                    dead_queues.append(queue)

            for dead in dead_queues:
                self._subscribers.discard(dead)

    def publish_sync(self, event: AgentEvent, store: Any = None) -> None:
        """Synchronously dispatch event into history, state machine, and queues."""
        self._history.append(event)
        self._update_agent_state_from_event(event)

        if store is not None:
            try:
                store.record_agent_event(event)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to persist agent event to store: %s", exc)

        dead_queues = []
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                try:
                    queue.get_nowait()
                    queue.put_nowait(event)
                except Exception:
                    dead_queues.append(queue)
            except Exception:
                dead_queues.append(queue)

        for dead in dead_queues:
            self._subscribers.discard(dead)

    def _update_agent_state_from_event(self, event: AgentEvent) -> None:
        """Synchronize agent visual state from event stream."""
        from .models import AGENTS_REGISTRY

        state = self.agent_states.get(event.agent_id)
        if not state:
            return

        state.updated_at = event.timestamp
        state.speech_bubble = event.speech_bubble

        if event.type == EventType.TASK_CREATED or event.type == EventType.TASK_STARTED:
            state.status = AgentStatus.WORKING
            state.current_task_id = event.task_id
            state.target_agent_id = None
        elif event.type == EventType.DELEGATED:
            state.status = AgentStatus.COMMUNICATING
            target_raw = event.metadata.get("target_agent")
            if target_raw:
                try:
                    target_id = AgentId(str(target_raw))
                    state.target_agent_id = target_id
                    target_defn = AGENTS_REGISTRY.get(target_id)
                    if target_defn:
                        state.target_position = target_defn.desk_coordinates
                except ValueError:
                    pass
        elif event.type == EventType.APPROVAL_REQUIRED:
            state.status = AgentStatus.WAITING_APPROVAL
            security_defn = AGENTS_REGISTRY.get(AgentId.SECURITY)
            if security_defn:
                state.target_position = security_defn.desk_coordinates
        elif event.type == EventType.ESCALATED:
            state.status = AgentStatus.ESCALATED
        elif event.type == EventType.TASK_FAILED:
            state.status = AgentStatus.ERROR
        elif event.type == EventType.TASK_COMPLETED:
            state.status = AgentStatus.COMPLETED
            state.current_task_id = None
            state.target_agent_id = None
            # Return to own desk
            defn = AGENTS_REGISTRY.get(event.agent_id)
            if defn:
                state.target_position = defn.desk_coordinates
        elif event.type == EventType.TOOL_CALLED:
            state.status = AgentStatus.INVESTIGATING

    def get_agent_states(self) -> dict[str, dict[str, Any]]:
        return {agent_id.value: state.to_dict() for agent_id, state in self.agent_states.items()}

    def get_recent_events(
        self,
        *,
        limit: int = 50,
        agent_id: str | None = None,
        task_id: str | None = None,
        workflow_id: str | None = None,
    ) -> list[dict[str, Any]]:
        events = list(self._history)
        if agent_id:
            events = [e for e in events if e.agent_id.value == agent_id]
        if task_id:
            events = [e for e in events if e.task_id == task_id]
        if workflow_id:
            events = [e for e in events if e.workflow_id == workflow_id]
        events.sort(key=lambda x: x.timestamp, reverse=True)
        return [e.to_dict() for e in events[:limit]]

    def reset(self) -> None:
        """Reset agent states to idle at their default desks."""
        from .models import AGENTS_REGISTRY

        self._history.clear()
        for agent_id, defn in AGENTS_REGISTRY.items():
            self.agent_states[agent_id] = AgentState(
                agent_id=agent_id,
                status=AgentStatus.IDLE,
                position=defn.desk_coordinates,
                speech_bubble=None,
            )


# Process-wide singleton event bus
event_bus = EventBus()
