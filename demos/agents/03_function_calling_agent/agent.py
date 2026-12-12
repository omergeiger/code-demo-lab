#!/usr/bin/env python3
"""
Function-calling agent using Claude's native tool-use API.

Claude returns tool_use blocks (possibly multiple at once) rather than plain text.
This demo shows the Claude-specific message format, parallel tool dispatch,
and typed parameter schemas — the pattern used in production Claude agents.
"""

import math
import os
import sys
import argparse
import random
import anthropic

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

DEFAULT_MODEL = "claude-haiku-4-5"
MAX_STEPS = 10

client = anthropic.Anthropic()

# ── Tool schemas (Claude input_schema format) ──────────────────────────────────

TOOLS = [
    {
        "name": "calculator",
        "description": "Evaluate a math expression using Python syntax. Supports all math module functions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Python math expression, e.g. 'sqrt(144) + 2**8' or 'factorial(10)'",
                }
            },
            "required": ["expression"],
        },
    },
    {
        "name": "wikipedia",
        "description": "Look up a topic on Wikipedia and return a short summary.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Article title or topic to look up, e.g. 'Eiffel Tower' or 'Python programming language'",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_weather",
        "description": "Return current weather conditions for a city. Data is simulated for demo purposes.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "City name, e.g. 'Paris' or 'Tokyo'",
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "Temperature unit. Defaults to celsius.",
                },
            },
            "required": ["city"],
        },
    },
]

# ── Tool implementations ───────────────────────────────────────────────────────

def calculator(expression: str) -> str:
    safe_globals = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
    try:
        result = eval(expression, {"__builtins__": {}}, safe_globals)
        return str(result)
    except Exception as e:
        return f"Error: {e}"


def wikipedia(query: str) -> str:
    import requests
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(query)}"
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "function-calling-agent-demo/1.0"})
        if r.status_code == 200:
            return r.json().get("extract", "No extract found.")[:600]
        return f"No Wikipedia article found for '{query}'."
    except requests.RequestException as e:
        return f"Search failed: {e}"


# Seeded so the same city always returns the same mock temperature within a run
_WEATHER_SEED = {
    "paris": (18, "partly cloudy"),
    "london": (14, "overcast"),
    "tokyo": (22, "sunny"),
    "new york": (20, "clear"),
    "sydney": (25, "sunny"),
    "berlin": (16, "light rain"),
    "dubai": (38, "sunny"),
    "moscow": (5, "snow"),
}

def get_weather(city: str, unit: str = "celsius") -> str:
    key = city.lower()
    if key in _WEATHER_SEED:
        temp_c, condition = _WEATHER_SEED[key]
    else:
        random.seed(hash(city) % 1000)
        temp_c = random.randint(5, 35)
        condition = random.choice(["sunny", "cloudy", "rainy", "windy"])

    if unit == "fahrenheit":
        temp = round(temp_c * 9 / 5 + 32, 1)
        unit_symbol = "°F"
    else:
        temp = temp_c
        unit_symbol = "°C"

    return f"{city}: {temp}{unit_symbol}, {condition}"


TOOL_MAP = {
    "calculator": calculator,
    "wikipedia": wikipedia,
    "get_weather": get_weather,
}

# ── Agent loop ─────────────────────────────────────────────────────────────────

def extract_text(content: list) -> str:
    return " ".join(block.text for block in content if hasattr(block, "text")).strip()


def run_agent(task: str, model: str = DEFAULT_MODEL, verbose: bool = False,
              tools: list = None, tool_map: dict = None) -> str:
    _tools = tools if tools is not None else TOOLS
    _tool_map = tool_map if tool_map is not None else TOOL_MAP

    print(f"\n{'='*60}")
    print(f"Task:  {task}")
    print(f"Model: {model}")
    print("=" * 60)

    messages = [{"role": "user", "content": task}]

    for step in range(1, MAX_STEPS + 1):
        print(f"\n── Step {step} " + "─" * 44)

        response = client.messages.create(
            model=model,
            max_tokens=2048,
            tools=_tools,
            messages=messages,
        )

        if verbose:
            print(f"  [stop_reason: {response.stop_reason}]")

        if response.stop_reason == "end_turn":
            answer = extract_text(response.content)
            print(answer)
            print(f"\n{'='*60}")
            print(f"Final Answer: {answer}")
            print("=" * 60)
            return answer

        # Claude may return multiple tool_use blocks in one response (parallel calls).
        # Collect all results before sending them back — they must be returned together.
        tool_results = []
        for block in response.content:
            if block.type == "text" and block.text.strip():
                print(f"  Claude: {block.text.strip()}")
            elif block.type == "tool_use":
                name, args = block.name, block.input
                print(f"  Tool:   {name}")
                if verbose:
                    if "code" in args:
                        print("  Code:")
                        for line in args["code"].splitlines():
                            print(f"    {line}")
                    else:
                        print(f"  Input:  {args}")

                if name not in _tool_map:
                    observation = f"Unknown tool '{name}'. Available: {', '.join(_tool_map)}"
                else:
                    observation = _tool_map[name](**args)

                print(f"  Result: {observation}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": observation,
                })

        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})

    return "Max steps reached without a final answer."


# ── Examples ───────────────────────────────────────────────────────────────────

EXAMPLE_TASKS = [
    # [0] default — two cities in one task → Claude calls get_weather twice in parallel
    "What is the weather like in Paris and London, and which city is warmer?",
    # wikipedia + calculator chain
    "What is the square root of the population of France, rounded to the nearest million?",
    # calculator only — pure math
    "What is 17 factorial divided by 16 factorial?",
    # parallel wikipedia lookups then calculator
    "How many times larger is the area of Russia than the area of Canada?",
    # weather with explicit unit (exercises optional enum param)
    "What is the temperature in Tokyo in Fahrenheit?",
    # multi-hop: wikipedia + calculator
    "In what year was Python first released, and how many years ago was that?",
]


def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Function-calling agent (Claude API)")
    parser.add_argument("task", nargs="*", help="Task to solve (default: weather comparison)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Claude model (default: {DEFAULT_MODEL})")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print stop_reason and tool inputs at each step")
    args = parser.parse_args()

    task = " ".join(args.task) if args.task else EXAMPLE_TASKS[0]
    run_agent(task, model=args.model, verbose=args.verbose)


if __name__ == "__main__":
    main()
