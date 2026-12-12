#!/usr/bin/env python3
"""
ReAct agent using Ollama's native tool calling (structured JSON schemas).

Loop: Tool call → Observation → ... → Final Answer
No system prompt engineering or regex parsing — the model emits structured tool_use blocks.
"""

import math
import sys
from datetime import datetime

import requests
from ollama import chat

DEFAULT_MODEL = "qwen2.5:7b"
MAX_STEPS = 10
MAX_TOOL_ERRORS = 3  # consecutive failed steps (tool errors, empty replies) before stopping

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": (
                "Evaluate one math expression in Python syntax. Supports + - * / ** and "
                "sqrt, round, abs, min, max, floor, ceil, log, exp, pi, factorial and the "
                "rest of Python's math module. No variables: write the numbers in. Use only "
                "numbers given in the question or returned by another tool; never a number "
                "from memory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "e.g. round(sqrt(2) * 100, 2)"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wikipedia",
            "description": (
                "Look up a Wikipedia article by title and return a short summary. Use it for "
                "any fact or number the question does not give, such as a population or a date."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Topic or article title to look up"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "datetime",
            "description": "Return the current date and time.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]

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


def get_datetime(**_ignored) -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


TOOL_MAP = {
    "calculator": calculator,
    "wikipedia": wikipedia,
    "datetime": get_datetime,
}

# ── Agent loop ─────────────────────────────────────────────────────────────────

def run_tool(name: str, args: dict) -> str:
    """Run one tool call. Any failure comes back as an 'Error: ...' observation."""
    if name not in TOOL_MAP:
        return f"Error: unknown tool '{name}'. Available: {', '.join(TOOL_MAP)}"
    try:
        return TOOL_MAP[name](**args)
    except TypeError as e:  # wrong or missing arguments
        return f"Error: bad arguments for {name}: {e}"


def run_agent(question: str, model: str = DEFAULT_MODEL):
    """Return the final answer, or None if the agent did not reach one."""
    print(f"\n{'='*60}")
    print(f"Question: {question}")
    print(f"Model:    {model}")
    print("=" * 60)

    messages = [{"role": "user", "content": question}]

    tool_errors = 0  # consecutive failed tool calls

    for step in range(1, MAX_STEPS + 1):
        print(f"\n── Step {step} " + "─" * 44)

        # Default sampling on purpose: at temperature 0, qwen2.5:7b emits the no-argument
        # datetime call in a form Ollama cannot parse, and the call is silently dropped.
        response = chat(model=model, messages=messages, tools=TOOLS)

        if not response.message.tool_calls:
            answer = (response.message.content or "").strip()
            if not answer:
                # An empty reply is not an answer. Ask once more, and count it like a tool error.
                print("[Empty reply: no tool call and no text]")
                tool_errors += 1
                if tool_errors >= MAX_TOOL_ERRORS:
                    print(f"\n[Stopped: {MAX_TOOL_ERRORS} failed steps in a row, no reliable answer]")
                    return None
                messages.append({"role": "user", "content": "Please call a tool or give your final answer."})
                continue
            print(answer)
            print(f"\n{'='*60}")
            print(f"Final Answer: {answer}")
            print("=" * 60)
            return answer

        messages.append(response.message)

        for call in response.message.tool_calls:
            name = call.function.name
            args = call.function.arguments
            print(f"Action:       {name}")
            print(f"Action Input: {args}")

            observation = run_tool(name, args)
            print(f"Observation:  {observation}")
            messages.append({"role": "tool", "content": observation, "tool_name": name})

            # A model whose tool keeps failing tends to "do the math itself" and answer
            # anyway. Stop instead, so a broken run is reported as broken.
            tool_errors = tool_errors + 1 if observation.startswith("Error") else 0
            if tool_errors >= MAX_TOOL_ERRORS:
                print(f"\n[Stopped: {MAX_TOOL_ERRORS} tool errors in a row, no reliable answer]")
                return None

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
