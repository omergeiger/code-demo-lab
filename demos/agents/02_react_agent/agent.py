#!/usr/bin/env python3
"""
ReAct (Reason + Act) agent running on a local Ollama model.

Loop: Thought → Action → Observation → ... → Final Answer

The model only writes text. This loop decides what that text means:
  - one Action per reply; the loop runs the real tool and returns its Observation
  - the model never writes an Observation itself: generation stops at "Observation:",
    and anything the model writes after its Action is discarded
  - a Final Answer counts only in a reply that has no Action
"""

import math
import re
import sys
from datetime import datetime

import requests
from ollama import chat

DEFAULT_MODEL = "llama3.2"
MAX_STEPS = 10

SYSTEM_PROMPT = """\
You are a reasoning agent that answers questions by using tools step by step.

Available tools:
  calculator   Evaluate one math expression in Python syntax.
               Supports + - * / ** and these functions: sqrt, round, abs, min, max,
               floor, ceil, log, exp, pi, factorial and the rest of Python's math module.
               Example input: round(sqrt(2) * 100, 2)
  wikipedia    Look up a Wikipedia article by its title and return a short summary.
               Example input: Demographics of France
  datetime     Return the current date and time. Input: none (leave it empty).

Each reply does exactly ONE of these two things.

To use a tool, reply in this format and then STOP:

Thought: <your reasoning about what to do next>
Action: <tool name only, e.g. calculator>
Action Input: <the input on this line, e.g. round(sqrt(2) * 100, 2)>

The system runs the tool and sends you the result as "Observation: ...".
Never write an Observation yourself and never guess what a tool will return.
Use only numbers that appear in the question or in an Observation. If you need a
fact you have not observed yet, look it up first.

When the observations so far are enough to answer, reply:

Thought: <your reasoning>
Final Answer: <your complete answer>
"""

# ── Tools ──────────────────────────────────────────────────────────────────────

# Names the calculator may use: Python's math module plus a few safe built-ins.
CALC_NAMES = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
CALC_NAMES.update({"round": round, "abs": abs, "min": min, "max": max, "int": int, "float": float})


def calculator(expression: str) -> str:
    try:
        return str(eval(expression, {"__builtins__": {}}, CALC_NAMES))
    except Exception as e:
        return f"Error: {e}. Write one expression with function calls, e.g. factorial(5) / sqrt(16)."


def wikipedia(query: str) -> str:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(query)}"
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "react-agent-demo/1.0"})
        if r.status_code == 200:
            return r.json().get("extract", "No extract found.")[:600]
        return f"No Wikipedia article found for '{query}'."
    except requests.RequestException as e:
        return f"Search failed: {e}"


def get_datetime(_: str) -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


TOOL_MAP = {
    "calculator": calculator,
    "wikipedia": wikipedia,
    "datetime": get_datetime,
}

# ── Parsing ────────────────────────────────────────────────────────────────────

def _unwrap_call_arg(arg: str) -> str:
    """'query="France"' or '"France"' → 'France'."""
    arg = arg.strip()
    arg = re.sub(r"^\w+\s*=\s*", "", arg)  # drop a keyword name
    if len(arg) >= 2 and arg[0] == arg[-1] and arg[0] in "\"'":
        arg = arg[1:-1]
    return arg.strip()


def parse_response(text: str) -> dict:
    """
    Read one model reply. Returns a dict with:
      kind     "action", "final" or None (neither found)
      thought  the model's reasoning
      tool     tool name (for an action)
      value    tool input (for an action) or the answer (for a final)
      kept     the part of the reply the loop accepts into the history

    An Action wins over a Final Answer in the same reply: the model has not seen the
    tool result yet, so any answer it wrote alongside the Action is a guess.
    """
    # Anything after a self-written result ("Observation: ...", "(Wikipedia response: ...")
    # is invented, so cut it off before reading the rest.
    kept = re.split(r"\n\s*\(?(?:Observation\b|\w+ response:)", text)[0].rstrip()

    thought_match = re.search(r"Thought:\s*(.+?)(?=\n\s*(?:Action|Final Answer):|$)", kept, re.S)
    thought = thought_match.group(1).strip() if thought_match else "(no thought)"

    action_match = re.search(r"^\s*Action:\s*(\w+)\s*(?:\((.*)\))?\s*$", kept, re.M)
    if action_match:
        input_match = re.search(r"^\s*Action Input:[ \t]*(.*)$", kept[action_match.end():], re.M)
        tool_input = input_match.group(1).strip() if input_match else ""
        # Small models often write 'Action: wikipedia(query="France")' and leave
        # Action Input empty. Accept the argument from inside the parentheses.
        if not tool_input and action_match.group(2):
            tool_input = action_match.group(2)
        # Keep the reply only up to the end of the Action Input line.
        end = action_match.end() + (input_match.end() if input_match else 0)
        return {"kind": "action", "thought": thought, "tool": action_match.group(1).lower(),
                "value": _unwrap_call_arg(tool_input), "kept": kept[:end].rstrip()}

    final_match = re.search(r"Final Answer:\s*(.+)", kept, re.S)
    if final_match:
        return {"kind": "final", "thought": thought, "tool": None,
                "value": final_match.group(1).strip(), "kept": kept}

    return {"kind": None, "thought": thought, "tool": None, "value": None, "kept": kept}

# ── ReAct loop ─────────────────────────────────────────────────────────────────

def run_agent(question: str, model: str = DEFAULT_MODEL):
    """Return the final answer, or None if the agent did not reach one."""
    print(f"\n{'='*60}")
    print(f"Question: {question}")
    print(f"Model:    {model}")
    print("=" * 60)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for step in range(1, MAX_STEPS + 1):
        print(f"\n── Step {step} " + "─" * 44)

        # stop: generation ends where a tool result would start, so the model
        #       cannot write one. temperature 0: the same question gives the same trace.
        response = chat(
            model=model,
            messages=messages,
            options={"stop": ["Observation:"], "temperature": 0},
        )
        reply = response.message.content.strip()
        print(reply)

        parsed = parse_response(reply)

        if parsed["kind"] == "final":
            print(f"\n{'='*60}")
            print(f"Final Answer: {parsed['value']}")
            print("=" * 60)
            return parsed["value"]

        if parsed["kind"] == "action":
            if parsed["kept"] != reply:
                print("\n[Ignored everything after the Action Input: the loop runs the tool, not the model]")
            tool = parsed["tool"]
            if tool in TOOL_MAP:
                observation = TOOL_MAP[tool](parsed["value"])
            else:
                observation = f"Unknown tool '{tool}'. Available: {', '.join(TOOL_MAP)}"
        else:
            observation = ("Your reply had neither an Action nor a Final Answer. Reply with "
                           "Thought, Action and Action Input, or with Thought and Final Answer.")

        print(f"\nObservation: {observation}")

        # The history keeps only what the loop accepted, never an invented result.
        messages.append({"role": "assistant", "content": parsed["kept"]})
        messages.append({"role": "user", "content": f"Observation: {observation}"})

    print(f"\n[No final answer after {MAX_STEPS} steps]")
    return None


EXAMPLE_QUESTIONS = [
    # [0] default — chains wikipedia lookup + calculator (reliable)
    "What is the square root of the population of France? "
    "Use the population as a whole number of people, and round the square root to a whole number.",
    # wikipedia only — single-tool lookup (reliable)
    "Who created the Linux kernel, and in what year?",
    # calculator only — pure math, no lookup needed (reliable)
    "What is 17 factorial divided by 16 factorial?",
    # multi-step chain — wikipedia for two facts, then calculator
    # (flaky on small models: watch where it goes wrong; see README "Expect some runs to fail")
    "What is the combined population of Paris and Berlin?",
    # datetime + calculator — grounded in today's date
    # (flaky on small models: watch where it goes wrong; see README "Expect some runs to fail")
    "How many years are left until the year 2050?",
    # math with a lookup — area formula applied to a real number (reliable)
    "What is the area of a circle whose radius equals the speed of sound in m/s?",
]

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else EXAMPLE_QUESTIONS[0]
    answer = run_agent(question, model=DEFAULT_MODEL)
    sys.exit(0 if answer is not None else 1)
