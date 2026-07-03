"""LLM-as-judge evaluator for the directory's curation quality.

For a link directory, "evaluate your agent's outputs" means: audit the
curation itself. Claude scores every resource 1-5 on three dimensions:

- clarity        — is the description specific and informative?
- lifecycle_fit  — do the lifecycle tags match what the resource does?
- category_fit   — is it filed under the right category?

Outputs agents/scores.json (raw scores) and agents/EVAL_REPORT.md
(readable report flagging anything scoring < 3 for maintainer review).

Usage:
    export ANTHROPIC_API_KEY=...
    python agents/evaluate.py

Pure functions (chunking, prompt building, report rendering) are
unit-tested in tests/test_agents.py without an API key.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "resources.json"
SCORES = Path(__file__).resolve().parent / "scores.json"
REPORT = Path(__file__).resolve().parent / "EVAL_REPORT.md"

CHUNK_SIZE = 10  # resources per API call
MODEL = "claude-opus-4-8"

SCORE_SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "clarity": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                    "lifecycle_fit": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                    "category_fit": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                    "note": {"type": "string"},
                },
                "required": ["name", "clarity", "lifecycle_fit", "category_fit", "note"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["scores"],
    "additionalProperties": False,
}

JUDGE_PROMPT = """You are auditing entries in a curated directory of \
LangChain/LangGraph resources. For each entry below, score 1-5:

- clarity: is the description specific and informative (5) or vague filler (1)?
- lifecycle_fit: do the lifecycle tags (build/observe/evaluate/deploy) match \
what the resource actually does per its description?
- category_fit: is the entry filed under a sensible category?

Add a one-sentence note only when a score is below 4 (explain why); \
otherwise note may be an empty string. Judge only from the given text — \
do not assume facts not present.

Entries:
{entries}"""


# ---------------------------------------------------------------- pure logic

def flatten() -> list[dict]:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    return [
        {
            "name": res["name"],
            "category": cat["title"],
            "lifecycle": res.get("lifecycle", []),
            "description": res["description"],
        }
        for cat in data["categories"]
        for res in cat["resources"]
    ]


def chunks(seq: list, n: int = CHUNK_SIZE) -> list[list]:
    return [seq[i:i + n] for i in range(0, len(seq), n)]


def build_prompt(entries: list[dict]) -> str:
    lines = [
        f"- name: {e['name']}\n  category: {e['category']}\n"
        f"  lifecycle: {', '.join(e['lifecycle'])}\n  description: {e['description']}"
        for e in entries
    ]
    return JUDGE_PROMPT.format(entries="\n".join(lines))


def low_scores(scores: list[dict], threshold: int = 3) -> list[dict]:
    """Entries where any dimension scored below the threshold."""
    dims = ("clarity", "lifecycle_fit", "category_fit")
    return [s for s in scores if any(s[d] < threshold for d in dims)]


def render_report(scores: list[dict]) -> str:
    dims = ("clarity", "lifecycle_fit", "category_fit")
    avg = {d: sum(s[d] for s in scores) / len(scores) for d in dims}
    flagged = low_scores(scores)
    lines = [
        "# Curation Quality Report",
        "",
        f"Generated {date.today().isoformat()} by `agents/evaluate.py` "
        f"(LLM-as-judge, model `{MODEL}`). {len(scores)} resources scored 1-5.",
        "",
        "| Dimension | Average |",
        "|---|---|",
        *(f"| {d} | {avg[d]:.2f} |" for d in dims),
        "",
        f"## Flagged for review ({len(flagged)})",
        "",
    ]
    if not flagged:
        lines.append("Nothing scored below 3 — the curation holds up.")
    for s in flagged:
        lines.append(
            f"- **{s['name']}** (clarity {s['clarity']}, lifecycle {s['lifecycle_fit']}, "
            f"category {s['category_fit']}): {s['note']}"
        )
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- LLM calls

def judge(entries: list[dict], client) -> list[dict]:
    response = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        output_config={"format": {"type": "json_schema", "schema": SCORE_SCHEMA}},
        messages=[{"role": "user", "content": build_prompt(entries)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Judge request was refused; retry or reduce chunk size.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)["scores"]


def main() -> int:
    import anthropic

    client = anthropic.Anthropic()
    entries = flatten()
    all_scores: list[dict] = []
    for i, batch in enumerate(chunks(entries), 1):
        print(f"judging chunk {i} ({len(batch)} entries)...")
        all_scores.extend(judge(batch, client))

    SCORES.write_text(json.dumps(all_scores, indent=2), encoding="utf-8")
    REPORT.write_text(render_report(all_scores), encoding="utf-8")
    flagged = low_scores(all_scores)
    print(f"Scored {len(all_scores)} resources -> {SCORES.name}, {REPORT.name}")
    print(f"{len(flagged)} flagged for review" if flagged else "Nothing flagged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
