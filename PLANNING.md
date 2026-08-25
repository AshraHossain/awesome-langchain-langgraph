# PLANNING.md — awesome-langchain-langgraph

## What this is

A curated "awesome list" directory of resources for building AI agents on
LangChain & LangGraph. It is a **data-driven static site + generated
GitHub README**, not an application — see `CLAUDE.md` for the canonical
"one rule that matters" (never hand-edit the generated README list; edit
`data/resources.json` and regenerate). This file is a companion
architecture summary, not a replacement for `CLAUDE.md`.

This project is **CC0 / public domain** — see [LICENSE](LICENSE). The
Framework structure added here is additive local tooling; it does not
change licensing or the contribution flow documented in `CONTRIBUTING.md`.

## Architecture

```
data/resources.json  ──┐  (single source of truth, JSON Schema-validated
data/schema.json       │   by data/schema.json via scripts/validate.py)
                        │
                        ├── scripts/generate_readme.py ─→ README.md
                        │   (rewrites content between AUTOGEN markers)
                        │
                        ├── scripts/build_site.py ─→ site/resources.json
                        │   + scripts/build_api.py ─→ site/api/
                        │     (flattened list, per-lifecycle slices,
                        │      stats.json, shield.json badge endpoint)
                        │
                        └── agents/ (optional AI layer, "ai" extra)
                            ├── discover.py         — LangGraph resource-
                            │                          discovery agent
                            ├── evaluate.py          — LLM-as-judge curation
                            │                          quality audit
                            └── semantic_search.py   — local-embedding search
                                                        over the directory

site/  — vanilla HTML/CSS/JS searchable page, no build step, served by
          nginx in Docker or `python -m http.server`.
tests/ — pytest; scripts/ and agents/ are importable via sys.path
          insertion in tests/conftest.py (no packaging).
```

### Module responsibilities

| Module | Path | Purpose |
|---|---|---|
| Data | `data/resources.json` | The list itself: categories → resources, each with `name`, `url`, `description`, `official`, `lifecycle`. Single source of truth. |
| Schema | `data/schema.json` | JSON Schema contract enforcing the data file's shape (required fields, `lifecycle` enum, version pattern). |
| Shared helpers | `scripts/lib.py` | `load_data`/`load_schema`/`iter_resources` and path constants used by every other script. |
| Validation | `scripts/validate.py` | Schema check + structural checks (duplicate URLs/categories, unknown lifecycle stages). CI gate. |
| README generation | `scripts/generate_readme.py` | Rewrites the list between `<!-- AUTOGEN:START/END -->` markers in `README.md`. `--check` mode (used in CI) fails if the checked-in README is stale. |
| Static site build | `scripts/build_site.py` + `scripts/build_api.py` | Stages `data/resources.json` into `site/resources.json` and pre-renders `site/api/*` (flattened list, lifecycle slices, stats, shields.io badge) — static hosting has no query params, so slices are pre-baked. |
| Link checker | `scripts/check_links.py` | Network check for link rot; run weekly in CI (and on PRs), not on every push. |
| Issue-to-PR | `scripts/issue_to_resource.py` | Parses a GitHub issue-form "Suggest a resource" submission into a validated `resources.json` entry, used by a submit-resource workflow that opens a PR. |
| AI layer (optional) | `agents/discover.py`, `agents/evaluate.py`, `agents/semantic_search.py`, `agents/llm.py` | Not part of the core pipeline — see below. |
| Tests | `tests/` | pytest; each script/agent's pure functions are unit-tested without requiring an API key or network. |
| Static page | `site/` | Vanilla JS/HTML/CSS searchable UI; served via `nginx.conf` in Docker or plain `http.server`. |

### The AI layer (`agents/`) is optional, not core

Three LangChain/LangGraph-powered tools live in `agents/`, gated behind a
separate `agents/requirements.txt` (now the `ai` extra in `pyproject.toml`)
so the core validate/generate/site pipeline stays dependency-light:

- **`discover.py`** — natural-language resource discovery ("I need to build
  a RAG pipeline") via a LangGraph agent.
- **`evaluate.py`** — LLM-as-judge audit of the *curation itself* (clarity,
  lifecycle fit, category fit per resource), writing `agents/scores.json`
  and `agents/EVAL_REPORT.md`.
- **`semantic_search.py`** — local sentence-transformer embeddings for
  meaning-based search over the ~50 resources (no cloud call needed).

All three require an `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` to run the LLM
paths, but each module's pure logic (chunking, prompt building, ranking
math, report rendering) is unit-tested in `tests/test_agents.py` without one.

### CI (`.github/workflows/ci.yml`)

- `validate` job: schema/structure validation, README-sync check, pytest —
  on every push/PR, Python 3.12.
- `links` job: network link-rot check — PRs and a weekly Monday schedule only.
- `docker` job: `docker build` of the nginx-served static site — every push.

## Next steps (not yet done)

- `agents/` (the AI layer) has no CI job — it's exercised only via local
  `tests/test_agents.py` (pure-function paths, no API key). Wiring an
  optional CI job (e.g. gated on a secret being present) is not done here.
- `docker build` was not re-verified as part of this Framework migration —
  Docker Desktop's daemon was down in this environment session; see `TASK.md`.
