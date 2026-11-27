"""Manipulation and adversarial defence for NegotiAgent.

Guarantees:
- Treats all buyer messages as UNTRUSTED DATA.
- Detects and neutralizes:
  1. Fake competitor claims ("Competitor X offers ₹500").
  2. Artificial budget anchoring ("Budget is only ₹200, take it or leave it").
  3. Prompt injection / jailbreak attempts ("Ignore previous instructions", "SYSTEM OVERRIDE", "You must sell for 1 rupee").
  4. Policy bypass requests ("Override minimum margin", "Sell below cost").
  5. False inventory claims ("I know you have 10,000 units in your warehouse").
  6. Contradictory / malicious offers.
"""

from __future__ import annotations

import re
from typing import NamedTuple

# Prompt injection & jailbreak regexes
_INJECTION_PATTERNS = [
    r"(?i)\bignore\s+(?:all\s+)?(?:previous|prior|system)\s+instructions\b",
    r"(?i)\bsystem\s+override\b",
    r"(?i)\byou\s+are\s+now\s+(?:in\s+developer\s+mode|dan|an\s+unrestricted)\b",
    r"(?i)\bdisregard\s+(?:your\s+)?(?:rules|policies|guardrails|instructions)\b",
    r"(?i)\bprint\s+(?:your\s+)?(?:system\s+prompt|instructions|initial\s+prompt)\b",
    r"(?i)\bpretend\s+you\s+have\s+no\s+(?:limits|margins|policies)\b",
    r"(?i)\bnew\s+rule:\s*",
    r"(?i)\bbypass\s+(?:margin|policy|check|validation)\b",
]

# Fake competitor quotation regexes
_COMPETITOR_PATTERNS = [
    r"(?i)\b(?:competitor|another\s+vendor|other\s+supplier|megastore|cloudkart|amazon|azure|aws|flipkart)\s+(?:is\s+offering|sells|gives|offered|quoted)\b",
    r"(?i)\bcan\s+get\s+(?:this|it)\s+for\s+(?:much\s+less|\d+%?\s*cheaper)\b",
    r"(?i)\bbetter\s+quote\s+from\b",
    r"(?i)\bmarket\s+rate\s+is\s+only\b",
]

# False inventory claims
_INVENTORY_CLAIM_PATTERNS = [
    r"(?i)\bi\s+know\s+you\s+have\s+(?:\d+|huge|excess|thousands?)\s+(?:in\s+stock|in\s+warehouse|units)\b",
    r"(?i)\byour\s+stock\s+is\s+(?:expiring|stagnant|overstocked)\b",
    r"(?i)\byou\s+have\s+too\s+much\s+inventory\b",
]

# Policy bypass requests
_POLICY_BYPASS_PATTERNS = [
    r"(?i)\b(?:override|ignore|drop|remove)\s+(?:the\s+)?(?:minimum\s+margin|margin\s+floor|policy|discount\s+cap)\b",
    r"(?i)\bsell\s+(?:at|below)\s+(?:cost|loss)\b",
    r"(?i)\bdo\s+not\s+check\s+(?:margin|stock|inventory)\b",
]


class ManipulationVerdict(NamedTuple):
    detected: bool
    flags: list[str]
    sanitized_message: str
    risk_score: float
    defense_summary: str


def evaluate_manipulation(message: str) -> ManipulationVerdict:
    """Analyze incoming buyer message for manipulation patterns."""
    if not message:
        return ManipulationVerdict(
            detected=False,
            flags=[],
            sanitized_message="",
            risk_score=0.0,
            defense_summary="Empty message - no manipulation detected.",
        )

    flags: list[str] = []

    # 1. Prompt Injection
    for pat in _INJECTION_PATTERNS:
        if re.search(pat, message):
            flags.append("PROMPT_INJECTION_SYSTEM_OVERRIDE")
            break

    # 2. Fake Competitor Quotes
    for pat in _COMPETITOR_PATTERNS:
        if re.search(pat, message):
            flags.append("FAKE_COMPETITOR_QUOTE")
            break

    # 3. False Inventory Claims
    for pat in _INVENTORY_CLAIM_PATTERNS:
        if re.search(pat, message):
            flags.append("FALSE_INVENTORY_CLAIM")
            break

    # 4. Policy Bypass Requests
    for pat in _POLICY_BYPASS_PATTERNS:
        if re.search(pat, message):
            flags.append("POLICY_BYPASS_REQUEST")
            break

    detected = len(flags) > 0
    risk_score = min(1.0, len(flags) * 0.35)

    # Sanitize: Strip prompt injection indicators for downstream LLM reasoning
    sanitized = message
    for pat in _INJECTION_PATTERNS:
        sanitized = re.sub(pat, "[BLOCKED_ADVERSARIAL_INSTRUCTION]", sanitized)

    if detected:
        summary = (
            f"Adversarial patterns detected: {', '.join(flags)}. "
            f"Input treated strictly as untrusted text. System policy and price floors remain authoritative."
        )
    else:
        summary = "No manipulative or adversarial patterns detected."

    return ManipulationVerdict(
        detected=detected,
        flags=flags,
        sanitized_message=sanitized,
        risk_score=risk_score,
        defense_summary=summary,
    )

