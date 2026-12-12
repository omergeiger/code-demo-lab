#!/usr/bin/env python3
"""
Code interpreter variant of the function-calling agent (03).

Reuses run_agent from the parent — same loop, same message format.
Introduces one tool: run_python(code) - runs model-written code in a plain subprocess (no sandbox) with execution feedback.
"""

import os
import sys
import subprocess
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent import DEFAULT_MODEL, run_agent

EXEC_TIMEOUT = 10  # seconds

# ── Tool schema ────────────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "run_python",
        "description": (
            "Execute Python code in a subprocess and return stdout + stderr. "
            "Use print() to emit results. Tracebacks are returned on failure so you can fix and retry."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Valid Python 3 code to execute.",
                }
            },
            "required": ["code"],
        },
    }
]

# ── Tool implementation ────────────────────────────────────────────────────────

def run_python(code: str) -> str:
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=EXEC_TIMEOUT,
        )
        output = (result.stdout + result.stderr).strip()
        return output if output else "(no output)"
    except subprocess.TimeoutExpired:
        return f"Error: execution timed out after {EXEC_TIMEOUT}s"


TOOL_MAP = {"run_python": run_python}

# ── Examples ───────────────────────────────────────────────────────────────────

EXAMPLE_TASKS = [
    "Compute the first 10 prime numbers and print their sum.",
    "What is the result of summing the squares of all odd numbers from 1 to 99?",
    "Generate the Fibonacci sequence up to 1000 and count how many values are even.",
    "Find all perfect numbers up to 1000 (a number equal to the sum of its proper divisors).",
    "Count words longer than 3 letters in 'the quick brown fox jumps over the lazy dog'.",
    # self-correction trigger: Claude reaches for matplotlib, fails, falls back to ASCII histogram
    (
        "Plot a histogram of word lengths in this text: "
        "'Call me Ishmael. Some years ago never mind how long precisely having little money in my "
        "purse and nothing particular to interest me on shore I thought I would sail about a little "
        "and see the watery part of the world.'"
    ),
]

DEFAULT_TASK = EXAMPLE_TASKS[-1]

def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Code interpreter agent (Claude API)")
    parser.add_argument("task", nargs="*", help="Task to solve (default: word-length histogram of a Moby Dick sentence)")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("-v", "--verbose", action="store_true", help="Print stop_reason and tool inputs at each step")
    args = parser.parse_args()

    task = " ".join(args.task) if args.task else DEFAULT_TASK
    run_agent(task, model=args.model, verbose=args.verbose, tools=TOOLS, tool_map=TOOL_MAP)


if __name__ == "__main__":
    main()
