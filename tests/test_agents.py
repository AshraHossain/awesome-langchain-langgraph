"""Tests for the AI layer's pure logic — no LLM, no API key, no model download."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agents"))

import discover
import semantic_search


# ---------------------------------------------------------------- discover tools

def test_search_finds_langgraph():
    out = discover.search_resources_impl("langgraph")
    assert "LangGraph" in out
    assert "http" in out


def test_search_no_match_is_honest():
    out = discover.search_resources_impl("zzz-no-such-thing")
    assert "No resources match" in out


def test_filter_by_lifecycle_valid_stage():
    out = discover.filter_by_lifecycle_impl("evaluate")
    assert "http" in out
    # every listed line with stages must actually include the stage
    for line in out.splitlines():
        if line.startswith("- "):
            assert "evaluate" in line


def test_filter_by_lifecycle_rejects_bad_stage():
    out = discover.filter_by_lifecycle_impl("banana")
    assert "Unknown stage" in out
    assert "build" in out  # lists valid stages


def test_list_categories_counts():
    out = discover.list_categories_impl()
    assert "resources)" in out
    assert len(out.splitlines()) >= 5


# ---------------------------------------------------------------- semantic search math

def test_corpus_flattens_all_resources():
    docs = semantic_search.corpus()
    assert len(docs) >= 40
    assert all({"name", "url", "text", "category"} <= set(d) for d in docs)


def test_cosine_identical_and_orthogonal():
    assert semantic_search.cosine([1, 0], [1, 0]) == 1.0
    assert semantic_search.cosine([1, 0], [0, 1]) == 0.0
    assert semantic_search.cosine([0, 0], [1, 1]) == 0.0  # zero vector guard


def test_rank_orders_by_similarity():
    vectors = [[1.0, 0.0], [0.0, 1.0], [0.9, 0.1]]
    top = semantic_search.rank([1.0, 0.0], vectors, k=2)
    assert [i for i, _ in top] == [0, 2]
    assert top[0][1] >= top[1][1]
