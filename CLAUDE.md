# code-demo-lab

This repo contains concise demo applications for ML/AI models, pipelines, and techniques across multiple domains.

## Purpose

Each demo should be self-contained, minimal, and illustrative of a specific model or technique. Prefer clarity over completeness — the goal is to understand the tool, not build production systems.

## Reference

Some domains have a landscape overview next to their demos (`demos/<domain>/<domain>_overview.md` or the domain README): libraries, model families, and when to use each. For example:
- [`demos/vision/vision_overview.md`](demos/vision/vision_overview.md) - computer vision
- [`demos/serving/README.md`](demos/serving/README.md) - model serving

## Demo Ideas Backlog

`docs/demo_ideas.md` is the authoritative backlog of demo ideas across all domains. It tracks both proposed ideas and completed demos (marked ✅ Done).

- **When deciding what to build next:** consult `docs/demo_ideas.md` first.
- **After a demo is completed:** update its status to `✅ Done` in `docs/demo_ideas.md`.
- **When a new idea is discussed or agreed on:** add it to the appropriate domain section in `docs/demo_ideas.md` before building.
- This file is a living document — keep it accurate and up to date.

## Skills

- `/create-demo` — creates a new self-contained demo following the established pattern (script, requirements, README with practitioner-level model background, venv, tested end-to-end). Uses `docs/demo_ideas.md` to select or register the demo.
- `/discuss-demo` - an interactive walkthrough of a demo: code, design decisions, alternatives, trade-offs.

## Conventions

- Demos are organized by domain: `demos/<domain>/<NN>_<short_name>/`. Variants nest inside their parent (e.g. `03_function_calling_agent/03a_code_interpreter/`); `demos/nlp/common_libraries/` holds several `clNN_*.py` scripts in one folder; `demos/oop/` holds the design patterns.
- Each demo has its own `requirements.txt` and a short `README.md` explaining what it shows
- Use `.venv` in the demo folder for its virtual environment (gitignored)
