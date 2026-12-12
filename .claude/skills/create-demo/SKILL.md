---
name: create-demo
description: Create a new self-contained ML/AI demo under demos/<domain>/. Follows the established pattern for this repo — script, requirements, README with practitioner-level model background, venv, tested end-to-end.
---

Create a new demo in this repo. Follow the steps below exactly.

## 1. Confirm the demo

Read `docs/demo_ideas.md` to understand what has been built and what is proposed.

**If the user specified a demo:** confirm the domain, demo number, name, and model/library before writing any files. If anything is ambiguous (input format, model variant, output format), ask before proceeding.

**If no demo was specified:** do not pick one silently. Instead, engage the user in a short discussion:
1. Show a condensed view of the proposed ideas from `docs/demo_ideas.md` (name + one-line description per domain).
2. Ask which domain and idea interests them, or whether they have something new in mind.
3. If they propose something not in the list, capture it — add it to `docs/demo_ideas.md` under the right domain before proceeding.
4. Confirm the final choice (domain, number, name, model) before writing any files.

## 2. Create the directory

```
demos/<domain>/<NN>_<short_name>/
```

Use the appropriate domain (e.g. `vision`, `nlp`, `audio`, `multimodal`) and a two-digit number within that domain's sequence (e.g. `01`, `02`).

## 3. Write the main script (e.g. `run.py` or a descriptive name like `detect.py`)

The script must be:
- **Self-contained** — runnable with `python <script>.py` from the demo directory
- **Minimal** — illustrates the model, not a production system
- **Default input bundled** — if the demo takes an image/file input, include a sample download fallback so it works out of the box
- **CLI argument** — accept an optional path argument to override the default input
- **Informative output** — print key results to stdout; save any visual output to a file (e.g. `output.jpg`)
- **Verbose mode** — always include a `--verbose` / `-v` flag that prints pipeline internals: model inputs/outputs, intermediate shapes or scores, what is being sent to each component, and any key values (e.g. embedding dims, retrieved chunks with scores, confidence values). Default output should be clean; verbose reveals the mechanics.

Do not add error handling for scenarios that can't happen. Trust library defaults.

## 4. Write `requirements.txt`

Pin only the direct dependencies with a minimum version (`>=`). Do not pin transitive deps.

## 5. Write `README.md`

The README has two parts:

**Part 1 — Operational** (brief):
- One-line description of what the demo does
- Model name, size, and what it was trained on
- Hardware note (MPS / CPU)
- Setup block: `python3 -m venv .venv`, activate, `pip install -r requirements.txt`
- Run block: default invocation + custom input invocation
- What to expect on first run (downloads, timing)

**Part 2 — Model Background** (practitioner-level):
Cover what a practitioner using this model is expected to be able to describe:
- What problem the model solves and how it fits in the domain landscape
- Architecture: key design decisions and why they matter
- Model variants / size tradeoffs if applicable (params, accuracy, speed)
- Training data: dataset name, scale, coverage, known gaps
- Key concepts needed to interpret results
- Practical considerations: relevant thresholds/knobs, when to fine-tune, export options

Use a table for model variants when there are multiple sizes. Keep sections concise — no padding.

## 6. Set up venv and test

```bash
cd demos/<domain>/<NN>_<short_name>
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python <script>.py
```

The demo must run successfully end-to-end before reporting it complete. Show the output to the user.

## 7. Update `docs/demo_ideas.md`

- Change the demo's status to `✅ Done` in its row.
- If the demo was not already in the list (it was proposed on the fly), add it to the appropriate domain section before marking it done.
- Keep the list accurate — it is the canonical record of what has been built and what is next.
