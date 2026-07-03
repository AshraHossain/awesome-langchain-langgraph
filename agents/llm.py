"""Provider-agnostic chat model factory.

Picks the provider from whichever API key is present:

    ANTHROPIC_API_KEY            -> Claude (claude-opus-4-8)
    GEMINI_API_KEY / GOOGLE_API_KEY -> Gemini (gemini-2.5-flash, free tier)

Override the model with the LLM_MODEL env var.
"""
from __future__ import annotations

import os

DEFAULTS = {
    "anthropic": "claude-opus-4-8",
    "google": "gemini-2.5-flash",
}


def provider() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "google"
    raise SystemExit(
        "No API key found. Set ANTHROPIC_API_KEY, or GEMINI_API_KEY for Gemini's free tier."
    )


def model_name(prov: str) -> str:
    return os.environ.get("LLM_MODEL") or DEFAULTS[prov]


def get_chat_model():
    prov = provider()
    name = model_name(prov)
    if prov == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=name, max_tokens=4096)
    # langchain-google-genai reads GOOGLE_API_KEY; accept GEMINI_API_KEY too
    os.environ.setdefault("GOOGLE_API_KEY", os.environ.get("GEMINI_API_KEY", ""))
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=name)
