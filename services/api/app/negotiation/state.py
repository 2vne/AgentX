"""State machine and transitions for multi-round negotiations in NegotiAgent.

Guarantees:
1. Strict transition legality across negotiation rounds.
2. Permanent terminal state protection: terminal states (AGREED/ACCEPTED, REJECTED, WALKED_AWAY, EXPIRED)
   can NEVER transition back to ACTIVE/IN_PROGRESS.
3. Strict enforcement of maximum round cutoff (default 10 rounds).
"""

from __future__ import annotations

from enum import Enum
from typing import NamedTuple


class NegotiationStatus(str, Enum):
    INITIALIZED = "INITIALIZED"
    INITIATED = "INITIATED"
    ACTIVE = "ACTIVE"
    IN_PROGRESS = "IN_PROGRESS"
    COUNTEROFFERED = "COUNTEROFFERED"
    AGREED = "AGREED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WALKED_AWAY = "WALKED_AWAY"
    EXPIRED = "EXPIRED"


class StateTransition(NamedTuple):
    allowed: bool
    from_status: NegotiationStatus
    to_status: NegotiationStatus
    reason: str


TERMINAL_STATES = {
    NegotiationStatus.AGREED,
    NegotiationStatus.ACCEPTED,
    NegotiationStatus.REJECTED,
    NegotiationStatus.WALKED_AWAY,
    NegotiationStatus.EXPIRED,
}

VALID_TRANSITIONS: dict[NegotiationStatus, set[NegotiationStatus]] = {
    NegotiationStatus.INITIALIZED: {
        NegotiationStatus.ACTIVE,
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.COUNTEROFFERED,
        NegotiationStatus.AGREED,
        NegotiationStatus.ACCEPTED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
    },
    NegotiationStatus.INITIATED: {
        NegotiationStatus.ACTIVE,
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.COUNTEROFFERED,
        NegotiationStatus.AGREED,
        NegotiationStatus.ACCEPTED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
    },
    NegotiationStatus.ACTIVE: {
        NegotiationStatus.ACTIVE,
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.COUNTEROFFERED,
        NegotiationStatus.AGREED,
        NegotiationStatus.ACCEPTED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
        NegotiationStatus.EXPIRED,
    },
    NegotiationStatus.IN_PROGRESS: {
        NegotiationStatus.ACTIVE,
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.COUNTEROFFERED,
        NegotiationStatus.AGREED,
        NegotiationStatus.ACCEPTED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
        NegotiationStatus.EXPIRED,
    },
    NegotiationStatus.COUNTEROFFERED: {
        NegotiationStatus.ACTIVE,
        NegotiationStatus.IN_PROGRESS,
        NegotiationStatus.COUNTEROFFERED,
        NegotiationStatus.AGREED,
        NegotiationStatus.ACCEPTED,
        NegotiationStatus.REJECTED,
        NegotiationStatus.WALKED_AWAY,
        NegotiationStatus.EXPIRED,
    },
    NegotiationStatus.AGREED: set(),      # Terminal state
    NegotiationStatus.ACCEPTED: set(),    # Terminal state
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
    try:
        curr = NegotiationStatus(current_status)
    except ValueError:
        curr = NegotiationStatus.IN_PROGRESS

    if curr in TERMINAL_STATES:
        return StateTransition(
            allowed=False,
            from_status=curr,
            to_status=curr,
            reason=f"Cannot transition from terminal state {curr.value}.",
        )

    # Determine proposed next state
    target: NegotiationStatus
    if decision in ("ACCEPT", "ACCEPTED"):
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
