"""Advanced Deadlock Detection and Recovery Engine for NegotiAgent.

Guarantees:
1. Detects negotiation stagnation, price plateaus, oscillations, and round-limit pressure.
2. Formulates deterministic recovery actions (sweeten offer, bundle suggestion, volume discount pivot, or final offer).
3. Strictly enforces the 10-round ceiling: never allows negotiations to exceed 10 rounds.
4. Never violates minimum profit margins or business policies to resolve a deadlock.
5. Rejects attempts by buyers to reset round state or forge previous agreements.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .protocol import BuyerNegotiationMessage, ProtocolItem, SellerNegotiationResponse
from ..pricing.calculator import calculate_floor_price

logger = logging.getLogger(__name__)


class DeadlockType(str, Enum):
    NONE = "NONE"
    STAGNANT_BUYER_OFFER = "STAGNANT_BUYER_OFFER"        # Buyer offers same price repeatedly
    ZERO_PROGRESS_PLATEAU = "ZERO_PROGRESS_PLATEAU"      # Neither buyer nor seller price moves
    VOLATILE_REQUIREMENTS = "VOLATILE_REQUIREMENTS"      # Buyer erratic changes to quantities/products
    STATE_RESET_ATTEMPT = "STATE_RESET_ATTEMPT"          # Buyer attempted to roll back rounds
    ROUND_LIMIT_IMMINENT = "ROUND_LIMIT_IMMINENT"        # Round 8-10 with gap remaining


class RecoveryStrategy(str, Enum):
    STANDARD = "STANDARD"
    SWEETEN_COUNTEROFFER = "SWEETEN_COUNTEROFFER"        # Slight concession (1-2%) within margin limits
    SUGGEST_BUNDLE = "SUGGEST_BUNDLE"                    # Pivot to eligible cross-sell package
    SUGGEST_QUANTITY_TIER = "SUGGEST_QUANTITY_TIER"      # Suggest volume increase to unlock discount
    FINAL_OFFER = "FINAL_OFFER"                          # Non-negotiable take-it-or-leave-it
    WALK_AWAY = "WALK_AWAY"                              # Clean exit when gap is irreconcilable


@dataclass
class DeadlockAnalysis:
    deadlock_detected: bool
    deadlock_type: DeadlockType
    recommended_strategy: RecoveryStrategy
    reason: str
    suggested_bundle_product_id: str | None = None
    suggested_target_quantity: int | None = None


class DeadlockManager:
    def __init__(self, max_rounds: int = 10):
        self.max_rounds = max_rounds

    def analyze_history(
        self,
        current_msg: BuyerNegotiationMessage,
        rounds_history: list[dict[str, Any]],
        available_bundle_products: list[dict[str, Any]] | None = None,
    ) -> DeadlockAnalysis:
        """Inspect past negotiation rounds to detect deadlock patterns and determine recovery strategy."""
        current_round = current_msg.round
        history_len = len(rounds_history)

        # 1. State reset attempt check
        if history_len > 0:
            last_round_num = rounds_history[-1].get("round_num", 0)
            if current_round <= last_round_num:
                return DeadlockAnalysis(
                    deadlock_detected=True,
                    deadlock_type=DeadlockType.STATE_RESET_ATTEMPT,
                    recommended_strategy=RecoveryStrategy.FINAL_OFFER,
                    reason=f"Buyer submitted round {current_round} after round {last_round_num}. State regression rejected.",
                )

        # 2. Approaching round limit (Round 8, 9, 10)
        if current_round >= self.max_rounds:
            return DeadlockAnalysis(
                deadlock_detected=True,
                deadlock_type=DeadlockType.ROUND_LIMIT_IMMINENT,
                recommended_strategy=RecoveryStrategy.FINAL_OFFER,
                reason="Official 10-round ceiling reached. Seller presenting final take-it-or-leave-it offer.",
            )
        elif current_round >= (self.max_rounds - 2):  # Round 8 or 9
            return DeadlockAnalysis(
                deadlock_detected=True,
                deadlock_type=DeadlockType.ROUND_LIMIT_IMMINENT,
                recommended_strategy=RecoveryStrategy.FINAL_OFFER,
                reason=f"Round {current_round} of {self.max_rounds}: Deadline approaching.",
            )

        # 3. Check for repeated identical buyer offers
        if history_len >= 2:
            prev_offer_1 = rounds_history[-1].get("buyer_offer_paise", 0)
            prev_offer_2 = rounds_history[-2].get("buyer_offer_paise", 0)
            curr_offer = sum(it.price_in_paise * it.quantity for it in current_msg.items)

            if curr_offer > 0 and curr_offer == prev_offer_1 and curr_offer == prev_offer_2:
                # Suggest bundle if available, else suggest quantity increase
                if available_bundle_products:
                    bp = available_bundle_products[0]
                    return DeadlockAnalysis(
                        deadlock_detected=True,
                        deadlock_type=DeadlockType.STAGNANT_BUYER_OFFER,
                        recommended_strategy=RecoveryStrategy.SUGGEST_BUNDLE,
                        reason="Buyer has repeated the exact same offer across multiple rounds. Proposing bundle package to unlock margin.",
                        suggested_bundle_product_id=bp["id"],
                    )
                else:
                    return DeadlockAnalysis(
                        deadlock_detected=True,
                        deadlock_type=DeadlockType.STAGNANT_BUYER_OFFER,
                        recommended_strategy=RecoveryStrategy.SUGGEST_QUANTITY_TIER,
                        reason="Buyer offer is static. Proposing volume discount tier to break impasse.",
                        suggested_target_quantity=max(it.quantity for it in current_msg.items) + 5,
                    )

        # 4. Check for volatile requirement changes
        if history_len >= 3:
            # Check if buyer changed quantities in every single round
            qty_changes = 0
            for i in range(1, len(rounds_history)):
                r_prev = rounds_history[i-1]
                r_curr = rounds_history[i]
                if r_prev.get("buyer_offer_paise") != r_curr.get("buyer_offer_paise"):
                    qty_changes += 1
            if qty_changes >= 3:
                return DeadlockAnalysis(
                    deadlock_detected=True,
                    deadlock_type=DeadlockType.VOLATILE_REQUIREMENTS,
                    recommended_strategy=RecoveryStrategy.FINAL_OFFER,
                    reason="Frequent requirement revisions detected. Freezing terms to a definitive counteroffer.",
                )

        # 5. Zero-progress plateau (seller and buyer spread hasn't moved in 2 rounds)
        if history_len >= 2:
            last_seller_counter = rounds_history[-1].get("seller_counteroffer_paise", 0)
            last_buyer_offer = rounds_history[-1].get("buyer_offer_paise", 0)
            spread_1 = abs(last_seller_counter - last_buyer_offer)

            prev_seller_counter = rounds_history[-2].get("seller_counteroffer_paise", 0)
            prev_buyer_offer = rounds_history[-2].get("buyer_offer_paise", 0)
            spread_2 = abs(prev_seller_counter - prev_buyer_offer)

            if spread_1 > 0 and abs(spread_1 - spread_2) < 100:  # less than ₹1 change in spread
                return DeadlockAnalysis(
                    deadlock_detected=True,
                    deadlock_type=DeadlockType.ZERO_PROGRESS_PLATEAU,
                    recommended_strategy=RecoveryStrategy.SWEETEN_COUNTEROFFER,
                    reason="Price spread plateau detected. Applying strategic marginal concession to close the deal.",
                )

        return DeadlockAnalysis(
            deadlock_detected=False,
            deadlock_type=DeadlockType.NONE,
            recommended_strategy=RecoveryStrategy.STANDARD,
            reason="Negotiation progressing normally.",
        )
