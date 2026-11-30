"""Unit tests for Challenge 1: Anticipatory Commerce."""

import pytest
from app.anticipatory.catalogue import ProductCatalogue
from app.anticipatory.filter_extractor import FilterExtractor
from app.anticipatory.agent import AnticipatoryAgent
from app.anticipatory.evaluator import AnticipatoryEvaluator


@pytest.fixture
def catalogue():
    return ProductCatalogue()


@pytest.fixture
def extractor():
    return FilterExtractor()


def test_catalogue_loading(catalogue):
    assert len(catalogue.products) == 1000
    res = catalogue.search(category="running shoes", limit=5)
    assert len(res) <= 5
    assert all(p["category"] == "running shoes" for p in res)


def test_catalogue_size_normalization(catalogue):
    # 'M' and 'Medium' should match both
    res_m = catalogue.search(category="jeans", size="M")
    assert len(res_m) > 0


def test_filter_extractor_basic(extractor):
    words = "looking for Nike black running shoes size 9 under 3000".split()
    state = extractor.extract_from_stream(words)
    assert state.brand == "Nike"
    assert state.colour == "black"
    assert state.category == "running shoes"
    assert state.size == "9"
    assert state.max_price == 3000


def test_filter_extractor_correction(extractor):
    words = "show me black sneakers size 8 no wait white sneakers under 2500".split()
    state = extractor.extract_from_stream(words)
    # The colour must be overridden to white
    assert state.colour == "white"
    assert len(state.corrections) >= 1
    assert state.corrections[0].old_value == "black"
    assert state.corrections[0].new_value == "white"


def test_filter_extractor_hinglish(extractor):
    words = "Sony ka peela headphones dikhao size medium budget do hazaar se kam".split()
    state = extractor.extract_from_stream(words)
    assert state.detected_language == "hinglish"
    assert state.colour == "yellow"  # peela -> yellow
    assert state.category == "headphones"
    assert state.max_price == 2000  # do hazaar -> 2000


def test_anticipatory_agent_early_commit(catalogue):
    agent = AnticipatoryAgent(catalogue=catalogue, confidence_threshold=0.85)
    words = "looking for Adidas black running shoes size 11 under 3500".split()
    res = agent.process_stream(words)

    assert res["committed_product"] is not None
    # Earliness words saved must be > 0 (committed early!)
    assert res["earliness_words_saved"] >= 1
    assert res["committed_at_word"] < len(words)


def test_anticipatory_agent_correction_handling(catalogue):
    agent = AnticipatoryAgent(catalogue=catalogue)
    words = "show me red running shoes size 7 no wait white running shoes from Nike under 3000".split()
    res = agent.process_stream(words)

    assert res["committed_product"] is not None
    assert res["committed_product"]["colour"] == "white"
    assert res["committed_product"]["brand"] == "Nike"


def test_evaluator_scorecard(catalogue):
    evaluator = AnticipatoryEvaluator(catalogue=catalogue, dataset_path="data/challenge1/dev.jsonl")
    res = evaluator.run_evaluation(max_samples=20)

    scorecard = res["scorecard"]
    assert scorecard["earliness_words_saved_avg"] > 0
    assert scorecard["accuracy_pct"] >= 80.0
    assert scorecard["wrong_commits_count"] <= 2
