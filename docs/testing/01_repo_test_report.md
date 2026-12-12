# Independent test report — code-demo-lab

- **Date:** 2026-12-12
- **Commit tested:** `26662cd` ("Initial public release"), fresh clone from GitHub (not the local copy)
- **Environment:** Linux x86_64, Python 3.13, 2 CPU cores, no GPU, no API keys, no Ollama
- **Scope:** (1) first-time visitor pass on the README and top-level files, (2) static checks on all 51 demos, (3) a limited set of runs, (4) this report. Nothing in the repo was changed except adding this file.

## Summary

The repo is in good shape: all 51 demos have a README, a `requirements.txt` and code that compiles; every relative link in every Markdown file resolves; no secrets are committed; all 46 OOP scripts and the RL demo ran cleanly. The findings below are mostly about promises in the README that the code doesn't fully keep, and one demo whose result contradicts its own explanation.

## Findings

Ordered by how much they'd confuse or mislead a first-time user.

### 1. Bandit demo: the result contradicts the README (medium)

`demos/rl/04_multi_armed_bandit` — the README presents UCB1 as the smarter strategy ("asymptotically optimal"), but the default run declares ε-greedy the winner by 2.5×:

| UCB1 `c` | steps | ε-greedy regret | UCB1 regret |
|---|---|---|---|
| 2.0 (default) | 1,000 | 73.8 | 182.4 |
| 2.0 | 10,000 | 458.6 | 593.5 |
| 1.414 (√2, textbook UCB1) | 1,000 | 73.8 | 132.9 |
| 1.414 | 10,000 | 458.6 | 360.3 |
| 0.5 | 1,000 | 73.8 | 35.3 |
| 0.5 | 10,000 | 458.6 | 70.2 |

`C = 2.0` over-explores for rewards in [0, 1] (textbook UCB1 is `c = √2`), and 1,000 steps is too short for the log-regret advantage to show. A learner who runs it gets the opposite of what the README teaches, with no explanation.

**Suggested fix:** use `c = √2` or lower and/or more steps, and add a short "what you should see and why" paragraph, ideally including the `c` sensitivity above.

Also in this demo: there's no argument parsing, so no `--verbose` flag (CONTRIBUTING requires one), and the step-by-step trace always prints, so the default output isn't "clean".

### 2. API keys: the root `.env.example` has no key entries (medium)

The README says demos that need a key read it from `.env` — "copy `.env.example`". But the root `.env.example` only has `HF_TOKEN` and `DEVICE`; there's no `ANTHROPIC_API_KEY` or `GEMINI_API_KEY`. Meanwhile four demos ship their own `.env.example` (03, 07, 09, 09a), so there are two conventions.

**Suggested fix:** add both keys, commented, to the root file, and either drop the per-demo copies or say in the README which one wins. `load_dotenv()` does find a root `.env` from a demo folder, so the root file is enough.

### 3. Setting `HF_TOKEN` silently sends demo 08 to the cloud (medium)

The README describes `HF_TOKEN` as optional and harmless ("needed only for gated models"). In `demos/agents/08_smolagents_code_agent/run.py`, if `HF_TOKEN` is set, the agent switches from local Ollama to the Hugging Face Inference API with `Qwen2.5-Coder-32B-Instruct`. So a user who followed the README's advice to put `HF_TOKEN` in `.env` sends their CSV and prompts to a hosted service, possibly using paid inference credits, without being told — which goes against the README's "no cloud" framing.

**Suggested fix:** make the backend an explicit flag (for example `--backend ollama|hf`, defaulting to Ollama), or at least print a clear one-line notice and mention it in the index's "Needs" column.

### 4. `DEVICE` override and CUDA support are inconsistent (medium for Linux/CUDA users)

The README says "PyTorch demos fall back to CPU (`DEVICE=cpu|cuda|mps` overrides)".

- **`DEVICE` is ignored by 6 of the 12 torch demos:** 13, 13a, audio 01, image_gen 01, serving 02 and vision 01.
- **CUDA is never picked automatically in vision 02–07.** Device selection there is `DEVICE or ("mps" if available else "cpu")`, so on a CUDA machine they silently run on CPU unless the user sets `DEVICE=cuda`. Only FLUX and 13a check for CUDA.

CONTRIBUTING says Linux/CUDA reports are "especially useful", so this is the audience that will hit it first.

**Suggested fix:** one shared device-picking snippet used everywhere: `DEVICE` env, then cuda, then mps, then cpu.

### 5. The Quick start doesn't work for anyone else yet (blocker for launch, expected for now)

The repo is **private**, so `git clone https://github.com/omergeiger/code-demo-lab.git` in the Quick start fails for anyone but the owner. That's fine if it's intentional before launch, but the commit message ("Initial public release") and any LinkedIn post should wait until visibility is switched.

### 6. The backlog has drifted from what was built (low)

`CLAUDE.md` calls `docs/demo_ideas.md` "authoritative", and `/create-demo` reads it, so drift there feeds into future demos:

- **Row 04** says "sandboxed subprocess" and is marked "Done (03a)", but 03a runs model code **unsandboxed**, as its own README and the main README say.
- **Row 07** says "structured extraction via local LLM", but the demo uses Anthropic and needs a key.
- **Row 13** says "run a smolagents agent", but the demo doesn't use smolagents (it's raw `transformers` inference, which matches the README).
- **Row 02** says "Claude/GPT agent … (search, calculator, code)", but it runs on Ollama.

### 7. One key-requiring demo crashes instead of explaining (low)

With no key set, `demos/ai_providers/02_anthropic_sdk_basics/chat.py` exits with a raw `KeyError: 'ANTHROPIC_API_KEY'` traceback. Demos 03 and 03a print a clear message in the same situation. Gemini 01 wasn't run.

### 8. `requirements.txt` hygiene (low)

- **Missing `>=` versions.** CONTRIBUTING asks for direct dependencies with `>=` versions, but several have none: everything in `nlp/common_libraries`, `ai_providers/02` (`anthropic`, `python-dotenv`), and `agents/03` (`requests`, `python-dotenv`).
- **Directly imported but not listed.** These all install anyway as dependencies of other packages, so nothing breaks today:
  - `pydantic` in agents/07
  - `numpy` in audio/01 and in nlp
  - `huggingface_hub` in image_gen/01 and in vision/06

### 9. Note: 03a isn't fully self-contained (informational)

`03a_code_interpreter/agent.py` imports `run_agent` from the parent's `agent.py` via `sys.path`. It works from its own venv (verified), but it breaks if someone copies just the 03a folder. A one-line note in its README would do.

## What passed

- **Structure:** all 51 demo folders have `README.md`, `requirements.txt` and at least one script; every `.py` file compiles (`py_compile`).
- **Links:** every relative link and image path in every `.md` file resolves, including the README gallery and discussion logs.
- **Secrets:** none committed. Only `sk-ant-...` placeholders appear, in READMEs and `.env.example` files. `.gitignore` covers `.env`, venvs, weights, outputs and the personal `/discuss-demo` profile.
- **Large downloads:** moondream2 and FLUX both ask before downloading, with a `--yes` bypass, as the README promises.
- **OOP:** all 46 scripts (`demo.py` and `real_world_demo.py` × 23 patterns) ran with plain Python 3.13, standard library only, with no errors.
- **RL bandit:** clean install in a fresh venv; ran in about 2 seconds and wrote `regret_curves.png` (see finding 1 for the result itself).
- **Agents 03 and 03a:** clean install from each demo's own `requirements.txt`; both exit with a clear message when no key is set.

## Not tested here

These need a GPU, large downloads, API keys or Ollama, so they were checked statically only: vision 01–07, image_gen 01, audio 01, serving 02, NLP common libraries, agents 01, 02, 02a, 05–09a, 13 and 13a, and AI providers 01 and 06.
