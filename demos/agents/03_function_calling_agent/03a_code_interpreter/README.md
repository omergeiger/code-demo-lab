# 03a — Code Interpreter Variant

A variant of `03_function_calling_agent` that replaces the three predefined tools (`calculator`, `wikipedia`, `get_weather`) with a single `run_python(code)` tool. Claude writes Python, sees the output (or traceback), and self-corrects.

The loop, message format, and schema contract are unchanged from demo 03 — only the tool changes.

> **Warning: this demo runs code the model writes, on your machine.** `run_python` executes Claude's code in a plain Python subprocess with your user's permissions (files, network); only a 10-second timeout applies. There is no sandbox. Run it in a container or VM if that matters to you.

**New concept:** execution feedback. Claude can verify and fix its own code by observing actual output.

**Reuses from parent:** `run_agent`, `DEFAULT_MODEL`. `agent.py` imports them from `../agent.py`, so keep this folder inside its parent: copied out on its own, it won't run.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Put `ANTHROPIC_API_KEY` in the repo-root `.env` (copy `.env.example`) or export it.

## Run

```bash
python agent.py
python agent.py "Find all perfect numbers up to 1000."
python agent.py -v "Sum the squares of all odd numbers from 1 to 99."
```

The default task is the Moby Dick histogram — see the self-correction note below.

## Self-correction demo (default task)

The default task asks Claude to plot a histogram of word lengths. It is designed to trigger the self-correction loop:

1. Claude reaches for `matplotlib` — fails with `ModuleNotFoundError` (not in the clean venv)
2. Claude tries `pip install matplotlib` — times out after 10s
3. Claude falls back to a stdlib ASCII histogram

**Known limitation:** if `matplotlib` happens to be installed in the venv, step 1 succeeds and the plot window opens in the UI. However, `subprocess.run` captures only stdout/stderr — it has no visibility into GUI windows. The subprocess then hits the 10s timeout waiting for the plot window to close, Claude receives a timeout error, and falls back to ASCII anyway. The end result is the same multi-step correction loop, but the matplotlib plot does briefly appear. This is a side effect of the subprocess not suppressing display output, not a bug in the agent logic.

## What changes vs demo 03

| | 03 (function calling) | 03a (code interpreter) |
|---|---|---|
| Tools | `calculator`, `wikipedia`, `get_weather` | `run_python` only |
| Tool output | Typed return value | stdout + stderr |
| Failure mode | Error string | Traceback (Claude can act on it) |
| Flexibility | Bounded by declared tools | Arbitrary Python |
| Isolation | `eval` with restricted builtins | `subprocess.run` with timeout (no sandbox) |

The subprocess is the natural generalization of the `eval` approach in demo 03's calculator — it supports imports, function definitions, and multi-step logic, but it isolates nothing: the code runs with your full permissions. A real deployment would run it in a container or a hosted sandbox.
