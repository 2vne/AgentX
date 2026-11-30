"""Filter extraction, mid-request correction handling, and Hinglish parsing for Anticipatory Commerce."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CorrectionEvent:
    field: str
    old_value: Any
    new_value: Any
    trigger_phrase: str
    word_index: int


@dataclass
class ExtractionState:
    category: Optional[str] = None
    colour: Optional[str] = None
    size: Optional[str] = None
    brand: Optional[str] = None
    max_price: Optional[int] = None
    min_price: Optional[int] = None
    corrections: list[CorrectionEvent] = field(default_factory=list)
    detected_language: str = "en"  # "en" or "hinglish"
    confidence_signals: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "colour": self.colour,
            "size": self.size,
            "brand": self.brand,
            "max_price": self.max_price,
            "min_price": self.min_price,
            "corrections": [
                {
                    "field": c.field,
                    "old_value": c.old_value,
                    "new_value": c.new_value,
                    "trigger_phrase": c.trigger_phrase,
                    "word_index": c.word_index,
                }
                for c in self.corrections
            ],
            "detected_language": self.detected_language,
        }


class FilterExtractor:
    """Extracts and updates shopping filters from partial token streams."""

    CATEGORIES = [
        "running shoes",
        "casual shoes",
        "sneakers",
        "t-shirt",
        "hoodie",
        "backpack",
        "smartwatch",
        "headphones",
        "jacket",
        "jeans",
    ]

    COLOUR_MAP = {
        # English
        "black": "black",
        "white": "white",
        "red": "red",
        "blue": "blue",
        "green": "green",
        "grey": "grey",
        "gray": "grey",
        "navy": "navy",
        "yellow": "yellow",
        "olive": "olive",
        "brown": "brown",
        "pink": "pink",
        # Hindi / Hinglish
        "kala": "black",
        "kaala": "black",
        "kali": "black",
        "safed": "white",
        "chitta": "white",
        "laal": "red",
        "lal": "red",
        "neela": "blue",
        "nila": "blue",
        "hara": "green",
        "hari": "green",
        "peela": "yellow",
    }

    BRANDS = [
        "Nike",
        "Adidas",
        "Puma",
        "Reebok",
        "Apple",
        "Sony",
        "Boat",
        "Levis",
        "Levi's",
        "Zara",
        "Woodland",
        "Samsung",
        "Noise",
    ]

    SIZE_WORDS = {
        # Shoe sizes (English & Hindi numbers)
        "six": "6",
        "cheh": "6",
        "chhah": "6",
        "seven": "7",
        "saat": "7",
        "sat": "7",
        "eight": "8",
        "aath": "8",
        "nine": "9",
        "nau": "9",
        "ten": "10",
        "dus": "10",
        "eleven": "11",
        "twelve": "12",
        # Apparel sizes
        "small": "S",
        "medium": "M",
        "large": "L",
        "extra large": "XL",
        "double xl": "XXL",
        "s": "S",
        "m": "M",
        "l": "L",
        "xl": "XL",
        "xxl": "XXL",
    }

    # Correction trigger phrases
    CORRECTION_TRIGGERS = [
        r"\bno wait\b",
        r"\bwait scratch that\b",
        r"\bactually make that\b",
        r"\bactually\b",
        r"\binstead of\b",
        r"\bnot\b",
        r"\brather\b",
        r"-- no wait",
    ]

    def __init__(self):
        self.brand_lookup = {b.lower(): b for b in self.BRANDS}

    def parse_budget_tokens(self, text: str) -> Optional[int]:
        """Detect numeric and spoken budgets (e.g. 2000, 2k, two thousand, do hazaar)."""
        # 1. Direct regex for numbers like 2000, 2500, ₹2000, Rs 2000
        m = re.search(r"(?:under|below|budget|tak|se kam|less than|within|price|₹|rs\.?)\s*(\d{3,6})", text, re.I)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                pass

        # 2. '2k' or '2.5k'
        m_k = re.search(r"(\d+(?:\.\d+)?)\s*k\b", text, re.I)
        if m_k:
            try:
                return int(float(m_k.group(1)) * 1000)
            except ValueError:
                pass

        # 3. Spelled-out English & Hindi numbers (two thousand, fifteen hundred, do hazaar, etc.)
        spoken_patterns = [
            (r"\bone\s*thousand\b|\bek\s*hazaar\b", 1000),
            (r"\bfifteen\s*hundred\b|\bpandrah\s*sau\b", 1500),
            (r"\btwo\s*thousand\b|\bdo\s*hazaar\b", 2000),
            (r"\btwenty\s*five\s*hundred\b", 2500),
            (r"\bthree\s*thousand\b|\bteen\s*hazaar\b", 3000),
            (r"\bfour\s*thousand\b|\bchar\s*hazaar\b", 4000),
            (r"\bfive\s*thousand\b|\bpaanch\s*hazaar\b", 5000),
            (r"\bseven\s*thousand\b|\bsaat\s*hazaar\b", 7000),
            (r"\bten\s*thousand\b|\bdus\s*hazaar\b", 10000),
        ]
        for pat, val in spoken_patterns:
            if re.search(pat, text, re.I):
                return val

        # 4. Fallback trailing standalone 3-5 digit number
        m_any = re.search(r"\b(\d{3,5})\b", text)
        if m_any:
            val = int(m_any.group(1))
            if 300 <= val <= 50000:
                return val

        return None

    def extract_from_stream(self, words: list[str]) -> ExtractionState:
        """Process a stream of words, applying corrections and tracking filter state."""
        full_text = " ".join(words).strip()
        state = ExtractionState()

        # Check language
        hinglish_markers = ["mujhe", "chahiye", "dikhao", "kala", "safed", "laal", "neela", "hara", "nau", "saat", "hazaar", "bhai", "tak", "kam"]
        if any(h in full_text.lower() for h in hinglish_markers):
            state.detected_language = "hinglish"

        # Check for corrections: split on correction markers
        # If text has e.g. "black -- no wait, white" or "Adidas actually Nike"
        has_correction = False
        for trig in self.CORRECTION_TRIGGERS:
            parts = re.split(trig, full_text, flags=re.I)
            if len(parts) > 1:
                has_correction = True
                # Parse prior clause and subsequent clause
                prior_clause = parts[0]
                post_clause = parts[1]

                # If prior had colour and post has another colour -> override!
                prior_col = self._find_colour(prior_clause)
                post_col = self._find_colour(post_clause)
                if prior_col and post_col and prior_col != post_col:
                    state.colour = post_col
                    state.corrections.append(
                        CorrectionEvent(
                            field="colour",
                            old_value=prior_col,
                            new_value=post_col,
                            trigger_phrase=trig,
                            word_index=len(prior_clause.split()),
                        )
                    )

                # If prior had brand and post has brand -> override!
                prior_br = self._find_brand(prior_clause)
                post_br = self._find_brand(post_clause)
                if prior_br and post_br and prior_br != post_br:
                    state.brand = post_br
                    state.corrections.append(
                        CorrectionEvent(
                            field="brand",
                            old_value=prior_br,
                            new_value=post_br,
                            trigger_phrase=trig,
                            word_index=len(prior_clause.split()),
                        )
                    )

                # If post has size -> override or set!
                post_sz = self._find_size(post_clause)
                prior_sz = self._find_size(prior_clause)
                if post_sz:
                    state.size = post_sz
                    if prior_sz and prior_sz != post_sz:
                        state.corrections.append(
                            CorrectionEvent(
                                field="size",
                                old_value=prior_sz,
                                new_value=post_sz,
                                trigger_phrase=trig,
                                word_index=len(prior_clause.split()),
                            )
                        )

        # Standard extraction (or fill in fields not affected by correction)
        if not state.colour:
            state.colour = self._find_colour(full_text)
        if not state.category:
            state.category = self._find_category(full_text)
        if not state.brand:
            state.brand = self._find_brand(full_text)
        if not state.size:
            state.size = self._find_size(full_text)

        # Budget extraction
        state.max_price = self.parse_budget_tokens(full_text)

        return state

    def _find_colour(self, text: str) -> Optional[str]:
        for token, canonical in self.COLOUR_MAP.items():
            if re.search(rf"\b{re.escape(token)}\b", text, re.I):
                return canonical
        return None

    def _find_category(self, text: str) -> Optional[str]:
        # Check two-word categories first, then single word
        for cat in sorted(self.CATEGORIES, key=lambda x: len(x), reverse=True):
            if re.search(rf"\b{re.escape(cat)}\b", text, re.I):
                return cat
        # Common aliases
        if re.search(r"\bshoes\b", text, re.I) and not re.search(r"\brunning|casual\b", text, re.I):
            return "casual shoes"
        if re.search(r"\btee\b|\btshirt\b", text, re.I):
            return "t-shirt"
        if re.search(r"\bwatch\b", text, re.I):
            return "smartwatch"
        return None

    def _find_brand(self, text: str) -> Optional[str]:
        for b_lower, b_canon in self.brand_lookup.items():
            if re.search(rf"\b{re.escape(b_lower)}\b", text, re.I):
                return b_canon
        return None

    def _find_size(self, text: str) -> Optional[str]:
        # 1. "size 9", "size nine", "size XL", "size One Size", "size Standard"
        m_phrase = re.search(r"\bsize\s+(one\s*size|standard|medium|extra\s*large|double\s*xl|[a-zA-Z0-9]+)\b", text, re.I)
        if m_phrase:
            raw_sz = m_phrase.group(1).lower().strip()
            if "one" in raw_sz and "size" in raw_sz:
                return "ONE SIZE"
            if raw_sz in ["standard", "std"]:
                return "STANDARD"
            if raw_sz in self.SIZE_WORDS:
                return self.SIZE_WORDS[raw_sz]
            if raw_sz.upper() in ["S", "M", "L", "XL", "XXL", "6", "7", "8", "9", "10", "11", "12"]:
                return raw_sz.upper()

        # 2. Check compound phrases like "one size" or "standard" anywhere in text
        if re.search(r"\bone\s*size\b", text, re.I):
            return "ONE SIZE"
        if re.search(r"\bstandard\b", text, re.I):
            return "STANDARD"

        # 3. Check standalone apparel sizes (S, M, L, XL, XXL)
        m_apparel = re.search(r"\b(XXL|XL|XS|S|M|L)\b", text)
        if m_apparel:
            # Check context: not part of 'I', 'a', etc.
            val = m_apparel.group(1).upper()
            if val in ["XXL", "XL", "XS"]:
                return val
            # For S, M, L ensure preceded or followed by size indicator or apparel words
            if re.search(rf"(?:size|colour|in|hoodie|t-shirt|jacket|jeans)\s+{val}\b|\b{val}\s+(?:under|below|size|from)", text, re.I):
                return val

        # 4. Check size words (six, seven, eight, nine, ten, small, medium, large, etc.)
        for word, sz_val in self.SIZE_WORDS.items():
            if word in ["s", "m", "l"]:
                continue
            if re.search(rf"\b{re.escape(word)}\b", text, re.I):
                return sz_val

        # 5. Direct shoe size digits (6-12)
        m_digit = re.search(r"\b([6-9]|1[0-2])\b", text)
        if m_digit:
            return m_digit.group(1)

        return None
