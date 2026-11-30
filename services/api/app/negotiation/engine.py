"""Core stateful Negotiation Engine for NegotiAgent.

Guarantees:
1. Deterministic pricing and policy validation control every monetary and stock decision.
2. The LLM NEVER sets prices, overrides margins, or fabricates stock claims.
3. Manipulation attempts are flagged and neutralized.
4. Strict 10-round cutoff with advanced deadlock recovery.
5. Atomic stock reservation and deduction prevent race conditions and overselling.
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
from .deadlock import DeadlockManager, DeadlockType, RecoveryStrategy
from ..agents.manipulation_defense import evaluate_manipulation
from ..policies.engine import BusinessPolicyEngine
from ..pricing.calculator import (
    calculate_floor_price,
    calculate_profit_and_margin,
    evaluate_volume_discount,
)
from ..pricing.bundles import evaluate_bundle
from ..store.db import Store
from ..pixelcrew.models import AgentEvent, AgentId, EventType, utc_now_iso
from ..pixelcrew.service import get_event_bus

logger = logging.getLogger(__name__)


class NegotiationEngine:
    def __init__(self, store: Store):
        self.store = store
        self.policy_engine = BusinessPolicyEngine(store)
        self.deadlock_manager = DeadlockManager(max_rounds=10)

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
        if current_status in ("AGREED", "ACCEPTED", "REJECTED", "WALKED_AWAY", "EXPIRED"):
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
        bus = get_event_bus()
        try:
            bus.publish_sync(
                AgentEvent(
                    id=f"ev_{nid}_{current_round}_neg_recv",
                    timestamp=utc_now_iso(),
                    agent_id=AgentId.NEGOTIATION,
                    type=EventType.TASK_STARTED,
                    message=f"Round {current_round}: Received buyer offer ({buyer_msg.action}) for {len(buyer_msg.items)} item(s)",
                    task_id=nid,
                    workflow_id=nid,
                    speech_bubble=f"Evaluating incoming Round {current_round} offer...",
                    metadata={"buyer_id": buyer_msg.buyer_id, "round": current_round},
                ),
                store=self.store,
            )
        except Exception as e:
            logger.debug("PixelCrew event dispatch error: %s", e)

        manipulation_verdict = evaluate_manipulation(buyer_msg.message)
        if manipulation_verdict.detected:
            self.store.record_audit_event("MANIPULATION_ATTEMPT_DETECTED", nid, "manipulation_defense", {
                "flags": manipulation_verdict.flags,
                "risk_score": manipulation_verdict.risk_score,
                "summary": manipulation_verdict.defense_summary,
                "buyer_message": buyer_msg.message,
            })

        # 2. Deadlock Detection & Analysis
        past_rounds = self.store.get_negotiation_rounds(nid)
        active_products = self.store.list_products(active_only=True)
        bundle_candidates = [
            p for p in active_products
            if p.get("is_bundle_eligible", 1) and p["id"] not in {it.product_id for it in buyer_msg.items}
        ]
        deadlock_analysis = self.deadlock_manager.analyze_history(
            current_msg=buyer_msg,
            rounds_history=past_rounds,
            available_bundle_products=bundle_candidates,
        )
        if deadlock_analysis.deadlock_detected:
            self.store.record_audit_event("DEADLOCK_DETECTED", nid, "deadlock_manager", {
                "deadlock_type": deadlock_analysis.deadlock_type.value,
                "recommended_strategy": deadlock_analysis.recommended_strategy.value,
                "reason": deadlock_analysis.reason,
            })

        # 3. Extract Requested Items & Verify Product Catalogue & Stock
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

            # Check effective stock accounting for active concurrent reservations
            effective_avail_stock = self.store.get_effective_available_inventory(product["id"])
            # If this negotiation already reserved some quantity, include that in effective availability
            current_reserved_by_neg = 0
            for r_item in self.store.list_reservations(status="ACTIVE", negotiation_id=nid):
                if r_item.get("product_id") == product["id"]:
                    current_reserved_by_neg += int(r_item.get("quantity", 0))

            if (effective_avail_stock + current_reserved_by_neg) < req_item.quantity:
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

        try:
            bus.publish_sync(
                AgentEvent(
                    id=f"ev_{nid}_{current_round}_inv_check",
                    timestamp=utc_now_iso(),
                    agent_id=AgentId.INVENTORY,
                    type=EventType.TOOL_CALLED,
                    message=f"Round {current_round}: Stock check complete. All in stock: {all_in_stock}.",
                    task_id=nid,
                    workflow_id=nid,
                    speech_bubble="Stock verified in inventory." if all_in_stock else "Insufficient stock available!",
                    metadata={"all_in_stock": all_in_stock},
                ),
                store=self.store,
            )
            bus.publish_sync(
                AgentEvent(
                    id=f"ev_{nid}_{current_round}_price_check",
                    timestamp=utc_now_iso(),
                    agent_id=AgentId.PRICING,
                    type=EventType.TOOL_CALLED,
                    message=f"Round {current_round}: Evaluated floor ₹{total_floor_paise/100:,.0f} vs offered ₹{total_offered_paise/100:,.0f}.",
                    task_id=nid,
                    workflow_id=nid,
                    speech_bubble=f"Floor: ₹{total_floor_paise/100:,.0f} | Target: ₹{total_base_paise/100:,.0f}",
                    metadata={"floor_paise": total_floor_paise, "offered_paise": total_offered_paise},
                ),
                store=self.store,
            )
        except Exception as e:
            logger.debug("PixelCrew event dispatch error: %s", e)

        # 4. Decision Logic with Deadlock Recovery
        seller_decision = "COUNTEROFFER"
        seller_items: list[ProtocolItem] = []
        seller_total_counter_paise = 0
        seller_reason = ""

        # Case A: Buyer explicit WALK_AWAY or REJECT
        if buyer_msg.action in ("WALK_AWAY", "REJECT"):
            seller_decision = "WALK_AWAY" if buyer_msg.action == "WALK_AWAY" else "REJECT"
            seller_reason = "Negotiation terminated by buyer."
            seller_items = buyer_msg.items
            self.store.release_reservation(negotiation_id=nid)

        # Case B: Round limit reached (Round 10)
        elif current_round >= 10:
            if total_offered_paise >= total_floor_paise and all_in_stock:
                seller_decision = "ACCEPT"
                seller_reason = "Final round reached. The offer meets our minimum thresholds; deal accepted."
                seller_items = buyer_msg.items
                seller_total_counter_paise = total_offered_paise
            else:
                seller_decision = "WALK_AWAY"
                seller_reason = "Final round (Round 10) reached without mutual agreement on permissible terms."
                seller_items = buyer_msg.items
                self.store.release_reservation(negotiation_id=nid)

        # Case C: Stock unavailable
        elif not all_in_stock:
            seller_decision = "REJECT"
            seller_reason = "Requested quantity exceeds our currently verified available inventory."
            seller_items = buyer_msg.items
            self.store.release_reservation(negotiation_id=nid)

        # Case D: Buyer accepted or offered list/target price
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

        # Case E: Buyer offered above floor price
        elif total_offered_paise >= total_floor_paise:
            if current_round >= 4 or deadlock_analysis.recommended_strategy == RecoveryStrategy.FINAL_OFFER:
                seller_decision = "ACCEPT"
                seller_reason = "After multi-round evaluation, your proposed terms are accepted."
                seller_items = buyer_msg.items
                seller_total_counter_paise = total_offered_paise
            else:
                seller_decision = "COUNTEROFFER"
                seller_items = []
                for item_eval in evaluated_items:
                    p = item_eval["product"]
                    qty = item_eval["quantity"]
                    offered = item_eval["offered_unit_paise"]
                    target = item_eval["volume_target_paise"]
                    floor = item_eval["floor_unit_paise"]
                    counter_unit = max(floor, (offered + target) // 2)

                    # Deadlock sweetening: if spread plateau, concede 1% towards floor
                    if deadlock_analysis.recommended_strategy == RecoveryStrategy.SWEETEN_COUNTEROFFER:
                        counter_unit = max(floor, int(counter_unit * 0.99))

                    seller_total_counter_paise += counter_unit * qty
                    seller_items.append(
                        ProtocolItem(
                            product_id=p["id"],
                            quantity=qty,
                            offered_unit_price=f"{counter_unit / 100:.2f}",
                        )
                    )
                seller_reason = f"We can offer a preferred rate of ₹{seller_total_counter_paise/100:,.2f} for this order."
                if deadlock_analysis.deadlock_detected:
                    seller_reason += f" [{deadlock_analysis.reason}]"

        # Case F: Buyer offered below floor price
        else:
            if manipulation_verdict.detected and total_offered_paise < (total_floor_paise * 0.6) and current_round >= 3:
                seller_decision = "WALK_AWAY"
                seller_reason = "We cannot accommodate terms that breach non-negotiable cost floors."
                seller_items = buyer_msg.items
                self.store.release_reservation(negotiation_id=nid)
            elif current_round >= 8 or deadlock_analysis.recommended_strategy == RecoveryStrategy.FINAL_OFFER:
                # Issue final take-it-or-leave-it floor counteroffer
                seller_decision = "COUNTEROFFER"
                seller_items = []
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
                seller_reason = f"FINAL OFFER: The lowest permissible price is ₹{seller_total_counter_paise/100:,.2f}."
            else:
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
                if deadlock_analysis.recommended_strategy == RecoveryStrategy.SUGGEST_BUNDLE and deadlock_analysis.suggested_bundle_product_id:
                    bp = self.store.get_product(deadlock_analysis.suggested_bundle_product_id)
                    if bp:
                        seller_reason += f" Recommendation: Bundle with '{bp['name']}' to qualify for an extra bundle discount."

        # 5. Deterministic Policy Validation
        policy_items = [
            {
                "product_id": s_item.product_id,
                "quantity": s_item.quantity,
                "offered_unit_price_paise": s_item.price_in_paise,
            }
            for s_item in seller_items
        ]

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
                self.store.release_reservation(negotiation_id=nid)
            elif not policy_result.round_limit_respected:
                seller_decision = "WALK_AWAY"
                seller_reason = "Negotiation exceeded 10 rounds limit."
                self.store.release_reservation(negotiation_id=nid)
            else:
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

            policy_result = self.policy_engine.validate_negotiation_action(
                current_round=current_round,
                items=[{"product_id": it.product_id, "quantity": it.quantity, "offered_unit_price_paise": it.price_in_paise} for it in seller_items],
                proposed_decision=seller_decision,
            )

        try:
            bus.publish_sync(
                AgentEvent(
                    id=f"ev_{nid}_{current_round}_sec_check",
                    timestamp=utc_now_iso(),
                    agent_id=AgentId.SECURITY,
                    type=EventType.TOOL_CALLED if (not manipulation_verdict.detected and policy_result.valid) else EventType.ESCALATED,
                    message=f"Round {current_round}: Security audit. Manipulation: {manipulation_verdict.detected}, Policy: {'Valid' if policy_result.valid else 'Violation'}.",
                    task_id=nid,
                    workflow_id=nid,
                    speech_bubble="Policy rules passed." if policy_result.valid else "Policy violation caught!",
                    metadata={"manipulation_detected": manipulation_verdict.detected, "policy_valid": policy_result.valid},
                ),
                store=self.store,
            )
        except Exception as e:
            logger.debug("PixelCrew event dispatch error: %s", e)

        # 6. Manage Stock Reservations on Active Counteroffer
        if seller_decision == "COUNTEROFFER":
            for s_item in seller_items:
                try:
                    self.store.create_reservation(
                        negotiation_id=nid,
                        product_id=s_item.product_id,
                        quantity=s_item.quantity,
                        duration_seconds=300,
                    )
                except Exception as e:
                    logger.warning("Reservation notice: %s", e)

        # 7. Deal Closure & Atomic Stock Deduction (if ACCEPT)
        next_action: Any = "AWAIT_BUYER"
        agreed_value = None
        agreed_profit = None

        if seller_decision == "ACCEPT":
            next_action = "CLOSE_DEAL"
            agreed_value = seller_total_counter_paise or total_offered_paise
            agreed_profit, agreed_margin = calculate_profit_and_margin(total_cost_paise, agreed_value)

            # Atomic Inventory Deduction & Consume Reservation
            deduct_tuples = [(it.product_id, it.quantity) for it in seller_items]
            try:
                self.store.deduct_inventory_atomic(deduct_tuples, reference_id=nid)
                self.store.consume_reservation(nid)
            except ValueError as e:
                self.store.release_reservation(negotiation_id=nid)
                return self._build_terminal_response(
                    nid=nid,
                    round_num=current_round,
                    decision="REJECT",
                    reason=f"Stock condition changed: {e}",
                    items=buyer_msg.items,
                    policy_valid=False,
                )

            # Idempotent Record Deal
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
            self.store.release_reservation(negotiation_id=nid)

        # 8. Update Negotiation State Machine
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

        # 9. Record Negotiation Round in History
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

        try:
            bus.publish_sync(
                AgentEvent(
                    id=f"ev_{nid}_{current_round}_neg_decision",
                    timestamp=utc_now_iso(),
                    agent_id=AgentId.NEGOTIATION,
                    type=EventType.ACTION_COMPLETED if seller_decision in ("ACCEPT", "COUNTEROFFER") else EventType.TASK_FAILED,
                    message=f"Round {current_round}: Dispatched {seller_decision}. {seller_reason}",
                    task_id=nid,
                    workflow_id=nid,
                    speech_bubble=f"Dispatched {seller_decision}.",
                    metadata={"decision": seller_decision, "counter_paise": seller_total_counter_paise},
                ),
                store=self.store,
            )
            bus.publish_sync(
                AgentEvent(
                    id=f"ev_{nid}_{current_round}_analytics_log",
                    timestamp=utc_now_iso(),
                    agent_id=AgentId.ANALYTICS,
                    type=EventType.TASK_COMPLETED,
                    message=f"Round {current_round}: Analytics recorded. Status={new_status}, Value=₹{(agreed_value or seller_total_counter_paise)/100:,.0f}.",
                    task_id=nid,
                    workflow_id=nid,
                    speech_bubble="Metrics & outcomes updated.",
                    metadata={"status": new_status, "agreed_value": agreed_value},
                ),
                store=self.store,
            )
        except Exception as e:
            logger.debug("PixelCrew event dispatch error: %s", e)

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
        self.store.release_reservation(negotiation_id=nid)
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

