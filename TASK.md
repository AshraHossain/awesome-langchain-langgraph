# TASK.md — awesome-langchain-langgraph

Priority task list. See `PLANNING.md` for architecture context.

## High priority

- [x] **UV-based dependency management** — root `pyproject.toml` (core deps
  mirrored from `requirements.txt`, plus the AI layer as an `ai` extra
  mirrored from `agents/requirements.txt`) + `uv.lock`. Core path fully
  verified with `uv sync`, `uv run python scripts/validate.py` (11
  categories, 51 resources), `uv run python scripts/generate_readme.py
  --check` (README in sync), and `uv run python -m pytest -q` (78 passed).
- [ ] **`ai` extra's local install not fully verified this session** —
  `uv sync --extra ai` *resolves* cleanly every time (confirmed repeatedly:
  the full dependency graph including `torch`/`sentence-transformers` is
  satisfiable, per `uv.lock`), but three attempts to actually complete the
  install in this session's environment left `torch` incomplete (missing
  `torch/version.py`) — most likely a slow/unstable connection for the
  large `torch` wheel rather than a real dependency conflict (an earlier
  `langchain_anthropic` `AttributeError` during one attempt was traced to
  running an import check concurrently against an in-progress install, not
  a genuine incompatibility — it did not reproduce on a clean sequential
  run). Re-run `uv sync --extra ai` on a stable connection and confirm with
  `uv run python -c "import langchain_anthropic, langgraph,
  sentence_transformers"` before relying on the `ai` extra.
- [ ] **`docker build` not re-verified this session** — Docker Desktop's
  daemon was down in the environment used for this migration
  (`failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`).
  The `docker` CI job builds on every push, so this is a local-environment
  gap, not a known project issue — re-run `docker build -t
  awesome-langchain-langgraph .` once Docker Desktop is back up.

## Medium priority

- [ ] **No CI coverage for the `agents/` AI layer's LLM-calling paths** —
  only the pure-function pieces (chunking, prompt building, ranking math,
  report rendering) are unit-tested without an API key. The actual
  discover/evaluate/semantic-search LLM calls are exercised manually.
- [ ] **`agents/embeddings.json`** (semantic_search.py's on-disk cache) is
  gitignored and must be rebuilt locally via `python agents/semantic_search.py
  --build` — not part of any automated step.
- [ ] **Untracked `agents/EVAL_REPORT.md` / `agents/scores.json`** were
  present in the working tree at the start of this migration (output of a
  prior local `evaluate.py` run) — left untracked/uncommitted as pre-existing,
  out-of-scope local artifacts.

## Low priority / infra

- [x] UV-based dependency management (`pyproject.toml` + `uv.lock`, `ai` extra).
- [x] CI workflow already existed (`.github/workflows/ci.yml`): validate +
  README-sync + tests on push/PR, weekly link check, Docker build on push.
- [x] LICENSE already correct for this project's purpose (CC0) — left
  untouched by this migration; see `PLANNING.md` and `README.md`'s Framework
  section for how the Framework structure coexists with CC0 licensing.
- [ ] Consider adding a lightweight `ai`-extra smoke test to CI (e.g. import
  each `agents/*.py` module under the extra, no live API call) so a breaking
  change to the optional layer doesn't go unnoticed between manual runs.
