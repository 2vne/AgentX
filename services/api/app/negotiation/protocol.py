"""JSON Communication Protocol for NegotiAgent (AgentX: Selling to Machines).

Version: 1.0
Specifies typed schemas for buyer messages and seller responses with strict validation.
Ensures internal cost prices and confidential business policies are NEVER exposed to buyer agents.
"""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class ProtocolItem(BaseModel):
    product_id: str
    quantity: int = Field(..., ge=1, description="Quantity requested")
    offered_unit_price: str = Field(..., description="Offered unit price formatted as string '₹12000.00' or '12000.00'")

    @property
    def price_in_paise(self) -> int:
        clean = self.offered_unit_price.replace("₹", "").replace("Rs.", "").replace(",", "").strip()
        try:
            return int(round(float(clean) * 100))
        except ValueError:
            return 0


class BuyerNegotiationMessage(BaseModel):
    protocol_version: str = Field("1.0", description="Protocol version, default '1.0'")
    negotiation_id: str = Field(..., description="Unique negotiation identifier")
    round: int = Field(..., ge=1, le=10, description="Current round index (1 to 10)")
    buyer_id: str = Field(..., description="Unique buyer agent identifier")
    action: Literal["MAKE_OFFER", "COUNTEROFFER", "ACCEPT", "REJECT", "WALK_AWAY"] = "MAKE_OFFER"
    items: list[ProtocolItem] = Field(..., min_length=1)
    message: str = Field("", description="Natural language justification or prompt from buyer")


class SellerPolicyStatus(BaseModel):
    valid: bool
    minimum_margin_respected: bool
    maximum_discount_respected: bool
    inventory_available: bool


class SellerNegotiationResponse(BaseModel):
    protocol_version: str = "1.0"
    negotiation_id: str
    round: int
    decision: Literal["ACCEPT", "COUNTEROFFER", "REJECT", "WALK_AWAY"]
    items: list[ProtocolItem]
    reason: str
    policy_validation: SellerPolicyStatus
    next_action: Literal["AWAIT_BUYER", "CLOSE_DEAL", "TERMINATED"]

    @field_validator("reason")
    @classmethod
    def sanitize_reason(cls, v: str) -> str:
        """Never expose internal cost prices, margin algorithms, or confidential parameters."""
        forbidden = ["cost_price", "paise", "cost price", "internal margin", "our margin floor", "profit_paise"]
        v_lower = v.lower()
        for f in forbidden:
            if f in v_lower:
                return "The counteroffer reflects our best permissible pricing for the requested volume and catalog specifications."
        return v

