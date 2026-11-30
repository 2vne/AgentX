"""Anticipatory Shopping Agent for Challenge 1: Anticipatory Commerce.

Predicts shopper filters, calculates confidence, runs early searches, and decides
when to commit to a product before the request finishes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from .catalogue import ProductCatalogue, catalogue_instance
from .filter_extractor import FilterExtractor, ExtractionState


@dataclass
class StepTelemetry:
    word_index: int
    current_word: str
    tokens_so_far: list[str]
    predicted_filters: dict[str, Any]
    candidate_count: int
    top_candidates: list[dict[str, Any]]
    confidence_score: float
    decision: str  # "WAIT" or "COMMIT"
    earliness_words_saved: int
    wasted_searches: int
    search_executed: bool
    correction_active: bool
    reason: str


class AnticipatoryAgent:
    """Online word-by-word streaming anticipatory agent."""

    def __init__(
        self,
        catalogue: Optional[ProductCatalogue] = None,
        confidence_threshold: float = 0.85,
        min_words_before_commit: int = 3,
        search_budget_limit: int = 5,
    ):
        self.catalogue = catalogue or catalogue_instance
        self.extractor = FilterExtractor()
        self.confidence_threshold = confidence_threshold
        self.min_words_before_commit = min_words_before_commit
        self.search_budget_limit = search_budget_limit

    def calculate_confidence(
        self,
        state: ExtractionState,
        candidate_count: int,
        word_index: int,
        total_words: int,
    ) -> float:
        """Calculate confidence score C in [0.0, 1.0]."""
        # Base filter completeness weight
        score = 0.0
        if state.category:
            score += 0.25
        if state.colour:
            score += 0.20
        if state.size:
            score += 0.20
        if state.brand:
            score += 0.20
        if state.max_price:
            score += 0.15

        # Catalogue selectivity multiplier
        if candidate_count == 0:
            # Incompatible constraints
            return 0.05
        elif candidate_count == 1:
            # Unique deterministic product identified!
            score = min(0.98, score * 1.35)
        elif candidate_count == 2:
            score = min(0.90, score * 1.15)
        elif candidate_count <= 4:
            score = score * 0.85
        elif candidate_count <= 8:
            score = score * 0.65
        else:
            # Too many candidates: cannot safely commit yet
            score = score * 0.40

        # Don't commit prematurely on fewer than min_words
        if word_index < self.min_words_before_commit:
            score = min(score, 0.60)

        return round(max(0.0, min(1.0, score)), 3)

    def process_stream(
        self,
        words: list[str],
        ground_truth_target_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Stream words one by one and record the agent's step-by-step telemetry."""
        history: list[StepTelemetry] = []
        is_committed = False
        committed_at_word: Optional[int] = None
        committed_product: Optional[dict[str, Any]] = None
        wasted_searches = 0
        total_searches = 0
        last_search_filters: Optional[dict[str, Any]] = None

        total_word_count = len(words)

        for idx in range(1, total_word_count + 1):
            sub_words = words[:idx]
            curr_word = words[idx - 1]

            # 1. Extract current filters & corrections
            state = self.extractor.extract_from_stream(sub_words)
            curr_filters = {
                "category": state.category,
                "colour": state.colour,
                "size": state.size,
                "brand": state.brand,
                "max_price": state.max_price,
            }

            # 2. Check if filters actually changed before searching (avoids wasted searches on stopwords)
            filters_changed = (curr_filters != last_search_filters)
            if state.corrections and last_search_filters:
                latest_corr = state.corrections[-1]
                if latest_corr.word_index == idx - 1:
                    wasted_searches += 1
                    # A correction invalidates prior early commitment!
                    if is_committed:
                        is_committed = False
                        committed_product = None
                        committed_at_word = None

            # 3. Decide whether to run early search
            has_meaningful_filter = bool(state.category or (state.colour and state.size) or state.brand)
            run_search = (
                filters_changed
                and has_meaningful_filter
                and (total_searches < self.search_budget_limit)
            )

            candidates: list[dict[str, Any]] = []
            cand_count = 0

            if run_search:
                total_searches += 1
                candidates = self.catalogue.search(
                    category=state.category,
                    colour=state.colour,
                    size=state.size,
                    brand=state.brand,
                    max_price=state.max_price,
                    limit=5,
                )
                cand_count = self.catalogue.count_matches(
                    category=state.category,
                    colour=state.colour,
                    size=state.size,
                    brand=state.brand,
                    max_price=state.max_price,
                )
                last_search_filters = curr_filters
                if cand_count == 0:
                    wasted_searches += 1
            elif last_search_filters:
                # Use previously cached search results
                candidates = self.catalogue.search(
                    category=state.category,
                    colour=state.colour,
                    size=state.size,
                    brand=state.brand,
                    max_price=state.max_price,
                    limit=5,
                )
                cand_count = self.catalogue.count_matches(
                    category=state.category,
                    colour=state.colour,
                    size=state.size,
                    brand=state.brand,
                    max_price=state.max_price,
                )
            else:
                cand_count = len(self.catalogue.products)

            # 4. Compute confidence score
            conf = self.calculate_confidence(state, cand_count, idx, total_word_count)

            # If committed, verify that committed product is still compatible with new filters
            if is_committed and committed_product:
                violates = False
                if state.category and committed_product["category"] != state.category.lower():
                    violates = True
                if state.colour and committed_product["colour"] != state.colour.lower():
                    violates = True
                if state.size and committed_product["size"] != state.size.upper():
                    violates = True
                if state.brand and committed_product["brand"].lower() != state.brand.lower():
                    violates = True
                if state.max_price and committed_product["price"] > state.max_price:
                    violates = True

                if violates:
                    # Revoke commitment: new constraints invalidated it!
                    is_committed = False
                    committed_product = None
                    committed_at_word = None
                    wasted_searches += 1

            # 5. Commit decision
            decision = "WAIT"
            reason = "Waiting for more discriminative filters."

            if not is_committed:
                # Target zero wrong commits: only early-commit if exactly 1 unique candidate matches
                if conf >= self.confidence_threshold and cand_count == 1 and candidates:
                    decision = "COMMIT"
                    is_committed = True
                    committed_at_word = idx
                    committed_product = candidates[0]
                    reason = f"High confidence ({conf:.0%}) with unique match identified ({candidates[0]['name']}). Committed early!"
                elif idx == total_word_count and candidates:
                    decision = "COMMIT"
                    is_committed = True
                    committed_at_word = idx
                    committed_product = candidates[0]
                    reason = "End of request reached. Committed to top match."
            else:
                decision = "COMMITTED"
                reason = f"Product already committed at word {committed_at_word}."

            earliness = max(0, total_word_count - idx) if (is_committed and committed_at_word == idx) else 0

            telemetry = StepTelemetry(
                word_index=idx,
                current_word=curr_word,
                tokens_so_far=sub_words,
                predicted_filters=curr_filters,
                candidate_count=cand_count,
                top_candidates=candidates[:3],
                confidence_score=conf,
                decision=decision,
                earliness_words_saved=earliness,
                wasted_searches=wasted_searches,
                search_executed=run_search,
                correction_active=bool(state.corrections),
                reason=reason,
            )
            history.append(telemetry)

        # Accuracy check if target provided
        accuracy = False
        wrong_commit = False
        if ground_truth_target_id and committed_product:
            accuracy = committed_product["id"] == ground_truth_target_id
            wrong_commit = not accuracy

        earliness_saved = (total_word_count - committed_at_word) if committed_at_word else 0

        return {
            "total_words": total_word_count,
            "committed_at_word": committed_at_word,
            "earliness_words_saved": earliness_saved,
            "committed_product": committed_product,
            "accuracy": accuracy,
            "wrong_commit": wrong_commit,
            "total_searches": total_searches,
            "wasted_searches": wasted_searches,
            "corrections_handled": len(state.corrections),
            "detected_language": state.detected_language,
            "steps": [
                {
                    "word_index": t.word_index,
                    "current_word": t.current_word,
                    "tokens_so_far": t.tokens_so_far,
                    "predicted_filters": t.predicted_filters,
                    "candidate_count": t.candidate_count,
                    "top_candidates": t.top_candidates,
                    "confidence_score": t.confidence_score,
                    "decision": t.decision,
                    "earliness_words_saved": t.earliness_words_saved,
                    "wasted_searches": t.wasted_searches,
                    "search_executed": t.search_executed,
                    "correction_active": t.correction_active,
                    "reason": t.reason,
                }
                for t in history
            ],
        }
