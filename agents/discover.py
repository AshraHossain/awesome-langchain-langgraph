"""LangGraph resource-discovery agent.

Ask in plain English ("I need to build a RAG pipeline") and the agent
searches the curated directory, reasons over lifecycle stages, and
recommends the right resources.

Usage:
    export ANTHROPIC_API_KEY=...       # setx on Windows
    pip install -r agents/requirements.txt
    python agents/discover.py "I need to evaluate my agent's outputs"

The tool functions are pure (no LLM) so they are unit-tested in
tests/test_agents.py without any API key.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "resources.json"

SYSTEM_PROMPT = """You are a resource-discovery assistant for the Awesome \
LangChain & LangGraph directory. Users describe what they want to build; you \
search the curated directory and recommend the best-fit resources.

Rules:
- Always ground recommendations in actual directory entries (use your tools).
- Map the user's goal to lifecycle stages: build, observe, evaluate, deploy.
- Recommend 3-6 resources max, each with its URL and a one-line reason.
- If nothing fits, say so honestly instead of inventing resources."""


# ---------------------------------------------------------------- pure logic

def _load() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def _iter_resources(data: dict):
    for cat in data["categories"]:
        for res in cat["resources"]:
            yield cat, res


def _fmt(cat: dict, res: dict) -> str:
    stages = ",".join(res.get("lifecycle", []))
    return f"- {res['name']} [{cat['title']}] ({stages}) {res['url']}\n  {res['description']}"


def search_resources_impl(query: str) -> str:
    """Substring search over name + description; returns formatted matches."""
    q = query.strip().lower()
    data = _load()
    hits = [
        _fmt(cat, res)
        for cat, res in _iter_resources(data)
        if q in (res["name"] + " " + res["description"]).lower()
    ]
    if not hits:
        return f"No resources match '{query}'. Try a broader keyword."
    return "\n".join(hits)


def filter_by_lifecycle_impl(stage: str) -> str:
    """List every resource tagged with a lifecycle stage (build/observe/evaluate/deploy)."""
    stage = stage.strip().lower()
    data = _load()
    valid = set(data["lifecycle_stages"])
    if stage not in valid:
        return f"Unknown stage '{stage}'. Valid stages: {', '.join(sorted(valid))}."
    hits = [
        _fmt(cat, res)
        for cat, res in _iter_resources(data)
        if stage in res.get("lifecycle", [])
    ]
    return "\n".join(hits)


def list_categories_impl() -> str:
    """List all directory categories with their descriptions and resource counts."""
    data = _load()
    return "\n".join(
        f"- {c['title']} ({len(c['resources'])} resources): {c['description']}"
        for c in data["categories"]
    )


# ---------------------------------------------------------------- agent

def build_agent():
    """Construct the LangGraph ReAct agent (imports deferred so the pure
    functions above stay importable without langchain installed)."""
    from langchain_anthropic import ChatAnthropic
    from langchain_core.tools import tool
    from langgraph.prebuilt import create_react_agent

    search_resources = tool(search_resources_impl)
    filter_by_lifecycle = tool(filter_by_lifecycle_impl)
    list_categories = tool(list_categories_impl)

    llm = ChatAnthropic(model="claude-opus-4-8", max_tokens=2048)
    return create_react_agent(
        llm,
        [search_resources, filter_by_lifecycle, list_categories],
        prompt=SYSTEM_PROMPT,
    )


def main() -> int:
    if len(sys.argv) < 2:
        print('usage: python agents/discover.py "describe what you want to build"')
        return 2
    agent = build_agent()
    query = " ".join(sys.argv[1:])
    result = agent.invoke({"messages": [("user", query)]})
    print(result["messages"][-1].content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
