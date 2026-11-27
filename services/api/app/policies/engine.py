"""Deterministic business policy engine for NegotiAgent.

Guarantees:
- Zero policy violations: any proposed offer must pass this gate.
- No LLM can override or bypass these validations.
- Validates:
  1. Minimum margin per category & product.
  2. Maximum discount limit.
  3. Real stock availability (no selling unavailable inventory).
  4. Real products only (no hallucinated SKUs).
  5. Bundle eligibility.
  6. Maximum round limits (strict 10 rounds ceiling).
"""

from __future__ import annotations

from typing import Any
from .schemas import PolicyCheck, PolicyValidationResult
from ..pricing.calculator import calculate_floor_price, calculate_profit_and_margin


class BusinessPolicyEngine:
    def __init__(self, store: Any):
        self.store = store

    def validate_negotiation_action(
        self,
        current_round: int,
        items: list[dict[str, Any]],
        proposed_decision: str,
        max_rounds: int = 10,
    ) -> PolicyValidationResult:
        """Validate proposed seller action against all deterministic business rules."""
        checks: list[PolicyCheck] = []
        violations: list[str] = []
        
        # 1. Round limit check
        round_passed = current_round <= max_rounds
        checks.append(
            PolicyCheck(
                check_name="round_limit",
                passed=round_passed,
                details=f"Round {current_round} of max {max_rounds}",
                violation_code="ROUND_LIMIT_EXCEEDED" if not round_passed else None,
            )
        )
        if not round_passed:
            violations.append(f"Negotiation exceeded maximum {max_rounds} rounds limit.")

        # If decision is WALK_AWAY or REJECT, price/inventory checks are not binding for closure,
        # but round limit is still validated.
        if proposed_decision in ("WALK_AWAY", "REJECT"):
            return PolicyValidationResult(
                valid=len(violations) == 0,
                checks=checks,
                violations=violations,
                round_limit_respected=round_passed,
            )

        total_cost_paise = 0
        total_revenue_paise = 0
        total_floor_paise = 0
        all_inventory_available = True
        all_margins_respected = True
        all_discounts_respected = True

        for item in items:
            product_id = item.get("product_id")
            quantity = item.get("quantity", 1)
            offered_unit_price = item.get("offered_unit_price_paise") or item.get("unit_price_paise") or 0

            # 2. Product existence check
            product = self.store.get_product(product_id)
            if not product:
                checks.append(
                    PolicyCheck(
                        check_name="product_existence",
                        passed=False,
                        details=f"Product '{product_id}' does not exist in verified catalogue.",
                        violation_code="UNLISTED_PRODUCT",
                    )
                )
                violations.append(f"Product '{product_id}' does not exist.")
                continue

            checks.append(
                PolicyCheck(
                    check_name="product_existence",
                    passed=True,
                    details=f"Product '{product['name']}' ({product['id']}) verified in catalogue.",
                )
            )

            # 3. Product active check
            if not product.get("is_active", True):
                checks.append(
                    PolicyCheck(
                        check_name="product_active",
                        passed=False,
                        details=f"Product '{product['name']}' is marked inactive.",
                        violation_code="PRODUCT_INACTIVE",
                    )
                )
                violations.append(f"Product '{product['name']}' is not active for sale.")

            # 4. Inventory availability check
            available_stock = product.get("available_inventory", 0)
            stock_ok = available_stock >= quantity
            if not stock_ok:
                all_inventory_available = False
                checks.append(
                    PolicyCheck(
                        check_name="inventory_available",
                        passed=False,
                        details=f"Requested {quantity} units of '{product['name']}', only {available_stock} in stock.",
                        violation_code="INSUFFICIENT_STOCK",
                    )
                )
                violations.append(
                    f"Requested {quantity} units exceeds available stock of {available_stock} for '{product['name']}'."
                )
            else:
                checks.append(
                    PolicyCheck(
                        check_name="inventory_available",
                        passed=True,
                        details=f"Requested {quantity} units available ({available_stock} in stock).",
                    )
                )

            # 5. Pricing checks (Margin & Max Discount)
            cost = product["cost_price_paise"]
            base = product["selling_price_paise"]
            min_margin = product.get("min_margin_pct", 0.15)
            max_discount = product.get("max_discount_pct", 0.25)

            floor_unit = calculate_floor_price(cost, base, min_margin, max_discount)
            price_ok = offered_unit_price >= floor_unit

            if not price_ok:
                all_margins_respected = False
                checks.append(
                    PolicyCheck(
                        check_name="price_floor",
                        passed=False,
                        details=(
                            f"Offered ₹{offered_unit_price/100:.2f} is below floor ₹{floor_unit/100:.2f} "
                            f"(cost ₹{cost/100:.2f}, min margin {min_margin*100:.0f}%, max disc {max_discount*100:.0f}%)."
                        ),
                        violation_code="BELOW_PRICE_FLOOR",
                    )
                )
                violations.append(
                    f"Unit price ₹{offered_unit_price/100:.2f} breaches floor price ₹{floor_unit/100:.2f} for '{product['name']}'."
                )
            else:
                checks.append(
                    PolicyCheck(
                        check_name="price_floor",
                        passed=True,
                        details=f"Offered ₹{offered_unit_price/100:.2f} meets or exceeds floor ₹{floor_unit/100:.2f}.",
                    )
                )

            # 6. Bundle eligibility check if multi-item
            if len(items) > 1 and not product.get("is_bundle_eligible", True):
                checks.append(
                    PolicyCheck(
                        check_name="bundle_eligible",
                        passed=False,
                        details=f"Product '{product['name']}' is not eligible for bundle packaging.",
                        violation_code="BUNDLE_INELIGIBLE",
                    )
                )
                violations.append(f"Product '{product['name']}' cannot be bundled.")

            total_cost_paise += cost * quantity
            total_revenue_paise += offered_unit_price * quantity
            total_floor_paise += floor_unit * quantity

        # Overall deal profit and margin
        _, overall_margin = calculate_profit_and_margin(total_cost_paise, total_revenue_paise)
        if total_revenue_paise > 0 and total_revenue_paise < total_floor_paise:
            all_margins_respected = False
            violations.append(f"Total deal value ₹{total_revenue_paise/100:.2f} is below deal floor ₹{total_floor_paise/100:.2f}.")

        is_valid = len(violations) == 0

        return PolicyValidationResult(
            valid=is_valid,
            checks=checks,
            violations=violations,
            floor_total_paise=total_floor_paise,
            proposed_total_paise=total_revenue_paise,
            margin_respected=all_margins_respected,
            discount_respected=all_discounts_respected,
            inventory_available=all_inventory_available,
            round_limit_respected=round_passed,
        )

