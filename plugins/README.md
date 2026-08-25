# plugins/

Reserved for SuperClaude Framework plugin extensions for this project.

No plugins are defined yet — and this project has no plugin registry. The
actual extension points, per `PLANNING.md`, are:

- **New resources/categories** — not code, just data: edit
  `data/resources.json` per `CONTRIBUTING.md`'s "How to add a resource".
- **The optional AI layer** (`agents/`) — `discover.py`, `evaluate.py`, and
  `semantic_search.py` are the closest thing this repo has to pluggable
  tooling: each is a standalone script gated behind the `ai` extra in
  `pyproject.toml`, independent of the core validate/generate/site pipeline
  and of each other. A new AI-assisted tool over the directory (e.g. a
  duplicate-detector, a staleness scorer) would naturally slot in here the
  same way.
- **Static API shape** (`scripts/build_api.py`) — new pre-rendered slices
  of `site/api/` (beyond the existing flattened list, lifecycle slices,
  stats, and shields.io badge) are pure functions of `data/resources.json`
  and would be added here.

This project remains **CC0 / public domain** — see `LICENSE`. Nothing under
`plugins/` changes that.
