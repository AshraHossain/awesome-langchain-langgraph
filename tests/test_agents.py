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


# ---------------------------------------------------------------- evaluator (LLM-as-judge)

import evaluate


def test_flatten_carries_category_and_lifecycle():
    entries = evaluate.flatten()
    assert len(entries) >= 40
    assert all({"name", "category", "lifecycle", "description"} <= set(e) for e in entries)


def test_chunks_cover_everything_without_overlap():
    seq = list(range(23))
    parts = evaluate.chunks(seq, 10)
    assert [len(p) for p in parts] == [10, 10, 3]
    assert [x for p in parts for x in p] == seq


def test_build_prompt_includes_every_entry():
    entries = evaluate.flatten()[:3]
    prompt = evaluate.build_prompt(entries)
    for e in entries:
        assert e["name"] in prompt
        assert e["description"] in prompt


def test_low_scores_flags_below_threshold_only():
    scores = [
        {"name": "good", "clarity": 5, "lifecycle_fit": 4, "category_fit": 5, "note": ""},
        {"name": "vague", "clarity": 2, "lifecycle_fit": 5, "category_fit": 5, "note": "too vague"},
    ]
    flagged = evaluate.low_scores(scores)
    assert [s["name"] for s in flagged] == ["vague"]


def test_render_report_has_averages_and_flags():
    scores = [
        {"name": "good", "clarity": 5, "lifecycle_fit": 5, "category_fit": 5, "note": ""},
        {"name": "vague", "clarity": 1, "lifecycle_fit": 5, "category_fit": 5, "note": "filler text"},
    ]
    md = evaluate.render_report(scores)
    assert "| clarity | 3.00 |" in md
    assert "**vague**" in md
    assert "filler text" in md


# ---------------------------------------------------------------- provider selection

import pytest

import llm


def _clear_keys(mp):
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "LLM_MODEL"):
        mp.delenv(k, raising=False)


def test_provider_prefers_anthropic(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("GEMINI_API_KEY", "y")
    assert llm.provider() == "anthropic"


def test_provider_picks_gemini_from_gemini_key(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "y")
    assert llm.provider() == "google"
    assert llm.model_name("google") == "gemini-2.5-flash"


def test_llm_model_override_wins(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("LLM_MODEL", "gemini-2.5-pro")
    assert llm.model_name("google") == "gemini-2.5-pro"


def test_no_key_is_a_clean_exit(monkeypatch):
    _clear_keys(monkeypatch)
    with pytest.raises(SystemExit):
        llm.provider()
