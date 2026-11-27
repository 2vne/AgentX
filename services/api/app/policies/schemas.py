"""Schemas for business policies in NegotiAgent."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CategoryPolicy(BaseModel):
    category: str
    min_margin_pct: float = Field(..., ge=0.0, le=1.0)
    max_discount_pct: float = Field(..., ge=0.0, le=1.0)
    bundle_discount_cap_pct: float = Field(0.20, ge=0.0, le=1.0)
    volume_discount_threshold: int = Field(10, ge=1)
    volume_discount_pct: float = Field(0.05, ge=0.0, le=1.0)


class GlobalPolicy(BaseModel):
    max_rounds: int = Field(10, ge=1, le=10)
    min_overall_margin_pct: float = Field(0.10, ge=0.0, le=1.0)
    max_overall_discount_pct: float = Field(0.35, ge=0.0, le=1.0)
    strict_inventory_lock: bool = True
    disallow_unlisted_products: bool = True
    cooldown_after_rejection_hours: int = 24


class PolicyCheck(BaseModel):
    check_name: str
    passed: bool
    details: str
    violation_code: str | None = None


class PolicyValidationResult(BaseModel):
    valid: bool
    checks: list[PolicyCheck]
    violations: list[str]
    floor_total_paise: int = 0
    proposed_total_paise: int = 0
    margin_respected: bool = True
    discount_respected: bool = True
    inventory_available: bool = True
    round_limit_respected: bool = True

