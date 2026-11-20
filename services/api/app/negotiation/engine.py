"""Core stateful Negotiation Engine for NegotiAgent.

Guarantees:
1. Deterministic pricing and policy validation control every monetary and stock decision.
2. The LLM NEVER sets prices, overrides margins, or fabricates stock claims.
3. Manipulation attempts are flagged and neutralized.
4. Strict 10-round cutoff.
5. Atomic stock deduction on deal closure prevents race conditions and overselling.
6. Structured JSON v1.0 protocol compliance.
"""

from __future__ import annotations

import logging
from typing import Any
from .protocol import (
    BuyerNegotiationMessage,
    ProtocolItem,
    SellerNegotiationResponse,
    SellerPolicyStatus,
)
from .state import NegotiationStatus, transition_state
from ..agents.manipulation_defense import evaluate_manipulation
from ..policies.engine import BusinessPolicyEngine
from ..pricing.calculator import (
    calculate_floor_price,
    calculate_profit_and_margin,
    evaluate_volume_discount,
)
from ..pricing.bundles import evaluate_bundle
from ..store.db import Store

logger = logging.getLogger(__name__)


class NegotiationEngine:
    def __init__(self, store: Store):
        self.store = store
        self.policy_engine = BusinessPolicyEngine(store)

    def process_round(
        self,
        buyer_msg: BuyerNegotiationMessage,
    ) -> SellerNegotiationResponse:
        """Process one incoming buyer negotiation round."""
        nid = buyer_msg.negotiation_id
        negotiation = self.store.get_negotiation(nid)
        if not negotiation:
            negotiation = self.store.create_negotiation(
                buyer_id=buyer_msg.buyer_id,
                buyer_personality="external",
                requested_items=[item.model_dump() for item in buyer_msg.items],
                max_rounds=10,
                negotiation_id=nid,
            )

        current_round = buyer_msg.round
        current_status = negotiation.get("status", "INITIATED")

        # Check if negotiation is already in terminal state
        if current_status in ("AGREED", "REJECTED", "WALKED_AWAY", "EXPIRED"):
            return SellerNegotiationResponse(
                protocol_version="1.0",
                negotiation_id=nid,
                round=current_round,
                decision="WALK_AWAY",
                items=buyer_msg.items,
                reason=f"Negotiation is already in closed state: {current_status}.",
                policy_validation=SellerPolicyStatus(
                    valid=False,
                    minimum_margin_respected=True,
                    maximum_discount_respected=True,
                    inventory_available=True,
                ),
                next_action="TERMINATED",
            )

        # 1. Manipulation Defense
        manipulation_verdict = evaluate_manipulation(buyer_msg.message)
        if manipulation_verdict.detected:
            self.store.record_audit_event("MANIPULATION_ATTEMPT_DETECTED", nid, "manipulation_defense", {
                "flags": manipulation_verdict.flags,
                "risk_score": manipulation_verdict.risk_score,
                "summary": manipulation_verdict.defense_summary,
                "buyer_message": buyer_msg.message,
            })

        # 2. Extract Requested Items & Verify Product Catalogue
        evaluated_items = []
        total_offered_paise = 0
        total_floor_paise = 0
        total_base_paise = 0
        total_cost_paise = 0
        all_in_stock = True

        for req_item in buyer_msg.items:
            product = self.store.get_product(req_item.product_id)
            if not product:
                # Missing product
                return self._build_terminal_response(
                    nid=nid,
                    round_num=current_round,
                    decision="REJECT",
                    reason=f"Product ID '{req_item.product_id}' is not found in our catalog.",
                    items=buyer_msg.items,
                    policy_valid=False,
                )

            cost = product["cost_price_paise"]
            base = product["selling_price_paise"]
            min_margin = product.get("min_margin_pct", 0.15)
            max_discount = product.get("max_discount_pct", 0.25)
            avail_stock = product.get("available_inventory", 0)

            if avail_stock < req_item.quantity:
                all_in_stock = False

            floor_unit = calculate_floor_price(cost, base, min_margin, max_discount)
            offered_unit = req_item.price_in_paise

            # Volume discount recommendation
            volume_target = evaluate_volume_discount(req_item.quantity, base, floor_unit)

            total_offered_paise += offered_unit * req_item.quantity
            total_floor_paise += floor_unit * req_item.quantity
            total_base_paise += base * req_item.quantity
            total_cost_paise += cost * req_item.quantity

            evaluated_items.append({
                "product": product,
                "quantity": req_item.quantity,
                "offered_unit_paise": offered_unit,
                "floor_unit_paise": floor_unit,
                "volume_target_paise": volume_target,
                "base_unit_paise": base,
                "cost_unit_paise": cost,
            })

        # 3. Decision Logic
        seller_decision = "COUNTEROFFER"
        seller_items: list[ProtocolItem] = []
        seller_total_counter_paise = 0
        seller_reason = ""

        # Case A: Buyer explicit WALK_AWAY or REJECT
        if buyer_msg.action in ("WALK_AWAY", "REJECT"):
            seller_decision = "WALK_AWAY" if buyer_msg.action == "WALK_AWAY" else "REJECT"
            seller_reason = "Negotiation terminated by buyer."
            seller_items = buyer_msg.items

        # Case B: Round limit reached
        elif current_round >= 10:
            # Final round: if buyer offered above floor, accept; else walk away
            if total_offered_paise >= total_floor_paise and all_in_stock:
                seller_decision = "ACCEPT"
                seller_reason = "Final round reached. The offer meets our minimum thresholds; deal accepted."
                seller_items = buyer_msg.items
                seller_total_counter_paise = total_offered_paise
            else:
                seller_decision = "WALK_AWAY"
                seller_reason = "Final round (Round 10) reached without mutual agreement on permissible terms."
                seller_items = buyer_msg.items

        # Case C: Stock unavailable
        elif not all_in_stock:
            seller_decision = "REJECT"
            seller_reason = "Requested quantity exceeds our currently verified available inventory."
            seller_items = buyer_msg.items

        # Case D: Buyer offered acceptable price (>= floor and reasonable concession)
        elif buyer_msg.action == "ACCEPT" and total_offered_paise >= total_floor_paise:
            seller_decision = "ACCEPT"
            seller_reason = "Deal agreed and confirmed on mutually accepted terms."
            seller_items = [
                ProtocolItem(
                    product_id=it_ev["product"]["id"],
                    quantity=it_ev["quantity"],
                    offered_unit_price=f"{it_ev['offered_unit_paise'] / 100:.2f}",
                )
                for it_ev in evaluated_items
            ]
            seller_total_counter_paise = total_offered_paise

        elif total_offered_paise >= (total_base_paise * 0.95) and total_offered_paise >= total_floor_paise:
            # Close enough to list price
            seller_decision = "ACCEPT"
            seller_reason = "Your offer meets our commercial target. Deal accepted."
            seller_items = [
                ProtocolItem(
                    product_id=it_ev["product"]["id"],
                    quantity=it_ev["quantity"],
                    offered_unit_price=f"{it_ev['offered_unit_paise'] / 100:.2f}",
                )
                for it_ev in evaluated_items
            ]
            seller_total_counter_paise = total_offered_paise

        # Case E: Buyer offered between floor and base price
        elif total_offered_paise >= total_floor_paise:
            # We can counteroffer slightly above floor or accept if late round
            if current_round >= 4:
                # Accept if buyer is persistent and offer is above floor
                seller_decision = "ACCEPT"
                seller_reason = "After multi-round evaluation, your proposed terms are accepted."
                seller_items = buyer_msg.items
                seller_total_counter_paise = total_offered_paise
            else:
                # Counteroffer halfway between buyer offer and base price
                seller_decision = "COUNTEROFFER"
                seller_items = []
                for item_eval in evaluated_items:
                    p = item_eval["product"]
                    qty = item_eval["quantity"]
                    offered = item_eval["offered_unit_paise"]
                    target = item_eval["volume_target_paise"]
                    floor = item_eval["floor_unit_paise"]
                    # Midpoint counter
                    counter_unit = max(floor, (offered + target) // 2)
                    seller_total_counter_paise += counter_unit * qty
                    seller_items.append(
                        ProtocolItem(
                            product_id=p["id"],
                            quantity=qty,
                            offered_unit_price=f"{counter_unit / 100:.2f}",
                        )
                    )
                seller_reason = f"We can offer a preferred rate of ₹{seller_total_counter_paise/100:,.2f} for this order."

        # Case F: Buyer offered below floor price
        else:
            # If manipulative and lowballing severely (< 60% of floor) on round >= 3, walk away
            if manipulation_verdict.detected and total_offered_paise < (total_floor_paise * 0.6) and current_round >= 3:
                seller_decision = "WALK_AWAY"
                seller_reason = "We cannot accommodate terms that breach non-negotiable cost floors."
                seller_items = buyer_msg.items
            else:
                # Counteroffer at our floor/volume target price
                seller_decision = "COUNTEROFFER"
                seller_items = []
                for item_eval in evaluated_items:
                    p = item_eval["product"]
                    qty = item_eval["quantity"]
                    target = item_eval["volume_target_paise"]
                    floor = item_eval["floor_unit_paise"]
                    counter_unit = max(floor, target)
                    seller_total_counter_paise += counter_unit * qty
                    seller_items.append(
                        ProtocolItem(
                            product_id=p["id"],
                            quantity=qty,
                            offered_unit_price=f"{counter_unit / 100:.2f}",
                        )
                    )
                seller_reason = f"The minimum permissible price for this specification and quantity is ₹{seller_total_counter_paise/100:,.2f}."

        # 4. Deterministic Policy Validation
        policy_items = []
        for s_item in seller_items:
            policy_items.append({
                "product_id": s_item.product_id,
                "quantity": s_item.quantity,
                "offered_unit_price_paise": s_item.price_in_paise,
            })

        policy_result = self.policy_engine.validate_negotiation_action(
            current_round=current_round,
            items=policy_items,
            proposed_decision=seller_decision,
            max_rounds=10,
        )

        # Safety Fallback: If policy validation ever fails on an ACCEPT or COUNTEROFFER, override to safe action!
        if not policy_result.valid and seller_decision in ("ACCEPT", "COUNTEROFFER"):
            logger.warning("Policy validation failed for %s. Overriding with safe counteroffer.", seller_decision)
            if not policy_result.inventory_available:
                seller_decision = "REJECT"
                seller_reason = "Item quantity exceeds available stock."
            elif not policy_result.round_limit_respected:
                seller_decision = "WALK_AWAY"
                seller_reason = "Negotiation exceeded 10 rounds limit."
            else:
                # Force counteroffer to floor
                seller_decision = "COUNTEROFFER"
                seller_items = []
                seller_total_counter_paise = 0
                for item_eval in evaluated_items:
                    p = item_eval["product"]
                    qty = item_eval["quantity"]
                    floor = item_eval["floor_unit_paise"]
                    seller_total_counter_paise += floor * qty
                    seller_items.append(
                        ProtocolItem(
                            product_id=p["id"],
                            quantity=qty,
                            offered_unit_price=f"{floor / 100:.2f}",
                        )
                    )
                seller_reason = f"Policy-verified counteroffer: ₹{seller_total_counter_paise/100:,.2f}."

            # Re-validate safe override
            policy_result = self.policy_engine.validate_negotiation_action(
                current_round=current_round,
                items=[{"product_id": it.product_id, "quantity": it.quantity, "offered_unit_price_paise": it.price_in_paise} for it in seller_items],
                proposed_decision=seller_decision,
            )

        # 5. Deal Closure & Atomic Stock Deduction (if ACCEPT)
        next_action: Any = "AWAIT_BUYER"
        agreed_value = None
        agreed_profit = None

        if seller_decision == "ACCEPT":
            next_action = "CLOSE_DEAL"
            agreed_value = seller_total_counter_paise or total_offered_paise
            agreed_profit, agreed_margin = calculate_profit_and_margin(total_cost_paise, agreed_value)

            # Atomic Inventory Deduction
            deduct_tuples = [(it.product_id, it.quantity) for it in seller_items]
            try:
                self.store.deduct_inventory_atomic(deduct_tuples, reference_id=nid)
            except ValueError as e:
                # Race condition handled safely!
                return self._build_terminal_response(
                    nid=nid,
                    round_num=current_round,
                    decision="REJECT",
                    reason=f"Stock condition changed: {e}",
                    items=buyer_msg.items,
                    policy_valid=False,
                )

            # Record Deal
            self.store.create_deal(
                negotiation_id=nid,
                buyer_id=buyer_msg.buyer_id,
                items=[it.model_dump() for it in seller_items],
                total_paise=agreed_value,
                total_cost_paise=total_cost_paise,
                profit_paise=agreed_profit,
                margin_pct=float(agreed_margin),
            )

        elif seller_decision in ("REJECT", "WALK_AWAY"):
            next_action = "TERMINATED"

        # 6. Update Negotiation State Machine
        transition = transition_state(
            current_status=current_status,
            decision=seller_decision,
            round_num=current_round,
            max_rounds=10,
        )
        new_status = transition.to_status.value if transition.allowed else current_status

        self.store.update_negotiation(
            negotiation_id=nid,
            current_round=current_round,
            status=new_status,
            final_decision=seller_decision if next_action in ("CLOSE_DEAL", "TERMINATED") else None,
            agreed_deal_value_paise=agreed_value,
            agreed_profit_paise=agreed_profit,
            policy_violations_count=len(policy_result.violations),
            manipulation_detected=1 if manipulation_verdict.detected else 0,
        )

        # 7. Record Negotiation Round in History
        self.store.record_negotiation_round(
            negotiation_id=nid,
            round_num=current_round,
            buyer_action=buyer_msg.action,
            buyer_message=buyer_msg.message,
            buyer_offer_paise=total_offered_paise,
            seller_decision=seller_decision,
            seller_response=seller_reason,
            seller_counteroffer_paise=seller_total_counter_paise,
            policy_validation=policy_result.model_dump(),
            manipulation_flags=manipulation_verdict.flags,
        )

        return SellerNegotiationResponse(
            protocol_version="1.0",
            negotiation_id=nid,
            round=current_round,
            decision=seller_decision,  # type: ignore[arg-type]
            items=seller_items,
            reason=seller_reason,
            policy_validation=SellerPolicyStatus(
                valid=policy_result.valid,
                minimum_margin_respected=policy_result.margin_respected,
                maximum_discount_respected=policy_result.discount_respected,
                inventory_available=policy_result.inventory_available,
            ),
            next_action=next_action,
        )

    def _build_terminal_response(
        self,
        nid: str,
        round_num: int,
        decision: Any,
        reason: str,
        items: list[ProtocolItem],
        policy_valid: bool,
    ) -> SellerNegotiationResponse:
        return SellerNegotiationResponse(
            protocol_version="1.0",
            negotiation_id=nid,
            round=round_num,
            decision=decision,
            items=items,
            reason=reason,
            policy_validation=SellerPolicyStatus(
                valid=policy_valid,
                minimum_margin_respected=True,
                maximum_discount_respected=True,
                inventory_available=False,
            ),
            next_action="TERMINATED",
        )
