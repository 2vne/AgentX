"""State machine and transitions for multi-round negotiations in NegotiAgent."""

from __future__ import annotations

from enum import Enum
from typing import NamedTuple


class NegotiationStatus(str, Enum):
    INITIATED = "INITIATED"
    IN_PROGRESS = "IN_PROGRESS"
    AGREED = "AGREED"
    REJECTED = "REJECTED"
    WALKED_AWAY = "WALKED_AWAY"
    EXPIRED = "EXPIRED"


class StateTransition(NamedTuple):
    allowed: bool
    from_status: NegotiationStatus
    to_status: NegotiationStatus
    reason: str


VALID_TRANSITIONS: dict[NegotiationStatus, set[NegotiationStatus]] = {
    NegotiationStatus.INITIATED: {
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.AGREED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
    },
    NegotiationStatus.IN_PROGRESS: {
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.AGREED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
        NegotiationStatus.EXPIRED,
    },
    NegotiationStatus.AGREED: set(),      # Terminal state
    NegotiationStatus.REJECTED: set(),    # Terminal state
    NegotiationStatus.WALKED_AWAY: set(), # Terminal state
    NegotiationStatus.EXPIRED: set(),     # Terminal state
}


def transition_state(
    current_status: str | NegotiationStatus,
    decision: str,
    round_num: int,
    max_rounds: int = 10,
) -> StateTransition:
    """Evaluate whether a state transition is legal."""
    curr = NegotiationStatus(current_status)

    if curr in (NegotiationStatus.AGREED, NegotiationStatus.REJECTED, NegotiationStatus.WALKED_AWAY, NegotiationStatus.EXPIRED):
        return StateTransition(
            allowed=False,
            from_status=curr,
            to_status=curr,
            reason=f"Cannot transition from terminal state {curr.value}.",
        )

    # Determine proposed next state
    target: NegotiationStatus
    if decision == "ACCEPT":
        target = NegotiationStatus.AGREED
    elif decision == "WALK_AWAY":
        target = NegotiationStatus.WALKED_AWAY
    elif decision == "REJECT":
        target = NegotiationStatus.REJECTED
    elif decision == "COUNTEROFFER":
        if round_num >= max_rounds:
            target = NegotiationStatus.EXPIRED
        else:
            target = NegotiationStatus.IN_PROGRESS
    else:
        target = NegotiationStatus.IN_PROGRESS

    if target not in VALID_TRANSITIONS.get(curr, set()):
        return StateTransition(
            allowed=False,
            from_status=curr,
            to_status=curr,
            reason=f"Transition from {curr.value} to {target.value} is not permitted.",
        )

    return StateTransition(
        allowed=True,
        from_status=curr,
        to_status=target,
        reason=f"Transitioned to {target.value} on decision {decision} at round {round_num}.",
    )

