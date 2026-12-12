# Contributing

New demos, fixes and platform reports are welcome.

## What makes a good demo

- **One model or technique**, shown end to end. Minimal: it illustrates the idea, not a production system.
- **Its own folder:** `demos/<domain>/<NN>_<short_name>/` with the script, a `requirements.txt` (direct dependencies only, `>=` versions) and a `README.md`.
- **Runs with no setup** beyond `python3 -m venv .venv`, `pip install -r requirements.txt` and `python <script>.py`. If it needs Ollama, an API key or a large download, say so at the top of its README. Downloads over 1 GB ask before downloading.
- **Works out of the box:** a default input (bundled or downloaded on first run), with an optional argument to use your own.
- **A `--verbose` / `-v` flag** that prints the internals: inputs and outputs of each step, shapes, scores. Default output stays clean.
- **A two-part README:**
  1. *Run it:* what it does, the model and its size, hardware, setup and run commands, what to expect on first run.
  2. *Background:* the problem, the architecture and its key design decisions, variants and trade-offs, at a practitioner level.

## How to add one

- **With Claude Code:** run `/create-demo` in this repo. It picks or registers the idea in [docs/demo_ideas.md](docs/demo_ideas.md), writes the demo in this format, builds the venv and runs it end to end.
- **By hand:** follow the pattern above and the conventions in [CLAUDE.md](CLAUDE.md). Add or update the demo's row in `docs/demo_ideas.md` and the [README](README.md) index.

## Pull requests

- One demo (or one fix) per pull request.
- Run the demo end to end from a fresh venv before opening the PR, and say which platform you ran it on. The repo is developed on Apple Silicon (M2); reports from Linux, Windows and CUDA machines are especially useful.
- No API keys, model weights or large outputs in the commit. A small reference output image for the README is fine.

## Ideas and issues

Open an issue with a demo request or a bug, or add a "Proposed" row to `docs/demo_ideas.md` in a pull request.
