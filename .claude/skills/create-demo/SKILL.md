---
name: create-demo
description: Create a new self-contained ML/AI demo under demos/<domain>/. Follows the established pattern for this repo — script, requirements, README with practitioner-level model background, venv, tested end-to-end.
---

Create a new demo in this repo. Follow the steps below exactly.

## 1. Confirm the demo

Read `docs/demo_ideas.md` to understand what has been built and what is proposed.

**If the user specified a demo:** confirm the domain, demo number, name, and model/library before writing any files. If anything is ambiguous (input format, model variant, output format), ask before proceeding.

**If no demo was specified:** do not pick one silently. Instead, engage the user in a short discussion:
1. Show a condensed view of the proposed ideas from `docs/demo_ideas.md` (name + one-line description per domain). If the user named a domain, show that domain's ideas in full and the other domains in one line.
2. Ask which domain and idea interests them, or whether they have something new in mind.
3. If they propose something not in the list, capture it — add it to `docs/demo_ideas.md` under the right domain before proceeding.
4. Confirm the final choice (domain, number, name, model) before writing any files.

## 2. Create the directory

```
demos/<domain>/<NN>_<short_name>/
```

Use the appropriate domain (e.g. `vision`, `nlp`, `audio`, `multimodal`) and a two-digit number within that domain's sequence (e.g. `01`, `02`). Use the number from the demo's row in `docs/demo_ideas.md`.

If the domain folder doesn't exist yet, create it. A `<domain>_overview.md` is optional; add one only when the user asks or the domain has several demos. Step 8 covers adding the new domain to the README.

## 3. Write the main script (e.g. `run.py` or a descriptive name like `detect.py`)

The script must be:
- **Self-contained** — runnable with `python <script>.py` from the demo directory
- **Minimal** — illustrates the model, not a production system
- **Default input bundled** — it must work out of the box. Prefer a small sample (under ~100 KB) committed with the demo; otherwise download it on first run into the demo folder. If the download host is unreachable from where you're testing, pick another source or bundle the file, and tell the user which you chose.
- **Git hygiene** — anything the script downloads or writes at runtime (data, weights, outputs) must be covered by `.gitignore`. Add a rule if the existing ones don't match.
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
- Model name, size, and what it was trained on (for models trained inside the demo, the training setup instead)
- Hardware note (CUDA / MPS / CPU). PyTorch demos pick CUDA, then MPS, then CPU, and honor the `DEVICE` env var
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

The demo must run successfully end-to-end before reporting it complete.

Before showing it, read the output as a learner would: is any number misleading (e.g. a small count rounded to 0%), any table showing values that mean nothing, or any result contradicting the README? Fix the script or the README first.

If the built demo differs in any way from what the user confirmed in step 1 (model, data, baseline, metric, output), say so explicitly when reporting: what changed and why. Never let the user discover a change in the output.

Then show the output to the user.

## 7. Update `docs/demo_ideas.md`

- Change the demo's status to `✅ Done` in its row.
- If the demo was not already in the list (it was proposed on the fly), add it to the appropriate domain section before marking it done.
- Keep the list accurate — it is the canonical record of what has been built and what is next.

## 8. Update the README index

- Add a row for the demo to its domain's table in `README.md` (Demo, What it shows, Needs). Leave Needs blank unless it needs Ollama, an API key, an HF token, a download over 1 GB, or runs model-written code.
- For a new domain: add a `### <Domain>` section with the same table header, and add the domain to the `Domains:` line under Structure. The README sections follow the order of the `Domains:` line: decide where the new domain goes in that line, and insert its section at the same position.
