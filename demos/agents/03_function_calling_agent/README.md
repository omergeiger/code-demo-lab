# Function-calling Agent (Claude API)

A tool-using agent built on Claude's native tool-use API. Claude returns typed `tool_use` content blocks — possibly multiple at once — rather than plain text. This demo shows the Claude-specific message format, parallel tool dispatch, and the `input_schema` contract that production Claude agents use.

**Model:** `claude-haiku-4-5` (fast, cheap — Haiku is the right choice for agentic loops)  
**Tools:** `calculator`, `wikipedia`, `get_weather` (mock)  
**Requires:** `ANTHROPIC_API_KEY`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
```

## Run

```bash
# Default: asks about weather in two cities — triggers parallel tool calls
python agent.py

# Custom question
python agent.py "What is the square root of the population of France?"
python agent.py "How many times larger is the area of Russia than Canada?"
python agent.py "What is the temperature in Tokyo in Fahrenheit?"

# Use a larger model
python agent.py --model claude-sonnet-4-6 "In what year was Python created, and how many years ago?"
```

More example questions are in the `EXAMPLE_TASKS` list in `agent.py`, each commented with which tools it exercises.

## What to expect

For the default question ("Paris and London weather"), Claude calls `get_weather` twice **in the same step** — both tool calls appear before any result is returned. The output with `-v` (which adds the `Input:` lines) looks like:

```
── Step 1 ──────────────────────────────────────────────────────
  Tool:   get_weather
  Input:  {'city': 'Paris'}
  Result: Paris: 18°C, partly cloudy
  Tool:   get_weather
  Input:  {'city': 'London'}
  Result: London: 14°C, overcast

── Step 2 ──────────────────────────────────────────────────────
Paris is warmer at 18°C vs London's 14°C.

Final Answer: Paris is warmer at 18°C vs London's 14°C.
```

Both tools run in the same step because Claude decided they were independent — it didn't need London's temperature before fetching Paris's. That's the parallel tool-call pattern.

---

## Model Background

### What problem function calling solves

LLMs output text. Text is hard to parse reliably — format slips, delimiters drift, regex breaks on edge cases. Function calling replaces that fragility with a typed contract: you declare what tools exist and what parameters they take, the model is fine-tuned to emit structured `tool_use` blocks, and your Python dispatches to a function directly with no parsing.

This demo uses Claude's API. Compare to `02_react_agent` (prompt-engineered, regex-parsed) and `02a` (Ollama native, OpenAI-format schemas). The underlying loop is the same across all three. The format differs.

### Claude's tool-use message format

Claude uses a content-block model. Every message is a list of typed blocks. A response that wants to call a tool looks like:

```json
{
  "role": "assistant",
  "content": [
    {"type": "text", "text": "I'll check the weather in both cities."},
    {"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "Paris"}},
    {"type": "tool_use", "id": "toolu_02", "name": "get_weather", "input": {"city": "London"}}
  ],
  "stop_reason": "tool_use"
}
```

You return tool results as a `user` turn containing `tool_result` blocks — one per call, matched by `tool_use_id`:

```json
{
  "role": "user",
  "content": [
    {"type": "tool_result", "tool_use_id": "toolu_01", "content": "Paris: 18°C, partly cloudy"},
    {"type": "tool_result", "tool_use_id": "toolu_02", "content": "London: 14°C, overcast"}
  ]
}
```

This alternating `assistant`/`user` pattern continues until Claude responds with `stop_reason: "end_turn"` and no `tool_use` blocks — that text is the final answer.

### Parallel tool calls

When a question requires multiple independent lookups, Claude returns them all in one response. You dispatch all calls, collect all results, and send them back together before the next LLM call. This is faster than sequential dispatch (latency of max(tools) instead of sum(tools)) and requires no extra code — the loop already handles a list of blocks.

```
Question: "weather in Paris and London?"
         │
         ▼
[Claude] → [tool_use: get_weather(Paris), tool_use: get_weather(London)]
         │
         ├── dispatch get_weather("Paris")  → "18°C, cloudy"
         └── dispatch get_weather("London") → "14°C, overcast"
         │
         ▼
[Claude, with both results] → "Paris is warmer at 18°C."
```

For sequential dependencies ("what is sqrt(population of France)?"), Claude calls `wikipedia` first, waits for the result, then calls `calculator` in the next step.

### The `input_schema` contract

Tools are declared with a JSON Schema under `input_schema`. Required vs optional parameters are explicit. Enum values constrain the model's choices. Claude was trained to honor this schema — it won't hallucinate a parameter name or pass the wrong type. Compare to `02_react_agent` where `llama3.2` occasionally emitted `Action: calculator(expr)` instead of `Action: calculator`, breaking the regex.

```python
{
    "name": "get_weather",
    "description": "Return current weather for a city.",
    "input_schema": {
        "type": "object",
        "properties": {
            "city": {"type": "string"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
        },
        "required": ["city"],   # unit is optional
    },
}
```

### Comparison to other demos

| | 02_react_agent | 02a (Ollama native) | **03 (this)** |
|---|---|---|---|
| Model | Ollama llama3.2 | Ollama qwen2.5:7b | Claude (hosted) |
| Schema format | System prompt text | OpenAI `function.parameters` | Claude `input_schema` |
| Parallel calls | No | No | Yes |
| Message format | text/regex | `.tool_calls` objects | content blocks array |
| API key needed | No | No | Yes |

The loop logic is identical across all three. The format is what changes.

---

## Extending to Production

### 1. Tool registry with decorators

Hardcoding a `TOOL_MAP` dict and a parallel `TOOLS` schema list is fragile — they can drift out of sync. The production pattern generates the schema from the function signature:

```python
@tool
def get_weather(city: str, unit: Literal["celsius", "fahrenheit"] = "celsius") -> str:
    """Return current weather for a city."""
    ...
```

The decorator inspects the type hints and docstring to produce the `input_schema` automatically. Adding a tool means writing one function. Frameworks like LangChain, LlamaIndex, and Anthropic's own SDK all support this pattern.

### 2. Move to real tool backends

The demo tools are stubs or simple APIs. Real agents call authenticated services:

| Demo tool | Production equivalent |
|---|---|
| `get_weather(city)` | OpenWeatherMap, WeatherAPI, internal meteorology service |
| `wikipedia(query)` | Tavily, SerpAPI, Bing Search with ranked snippets |
| `calculator(expr)` | E2B sandboxed code interpreter — arbitrary Python, not just math |

The agent loop is tool-agnostic. Swapping implementations requires no loop changes.

### 3. Real parallel dispatch

This demo dispatches parallel tool calls sequentially in a Python `for` loop — the speedup is notional. Production runs them concurrently:

```python
import asyncio

async def dispatch_all(tool_calls):
    return await asyncio.gather(*[dispatch_async(call) for call in tool_calls])
```

With network tools (weather, search), this cuts step latency from `sum(tool_latencies)` to `max(tool_latency)`.

### 4. Structured output extraction

The tool-use API is also the right pattern for structured data extraction — not just action dispatch. Define a "schema" tool that the model is forced to call:

```python
client.messages.create(
    model=model,
    tools=[person_schema_tool],
    tool_choice={"type": "tool", "name": "extract_person"},  # force the call
    messages=[{"role": "user", "content": text}],
)
```

Claude returns a validated JSON object in the tool call arguments. No output parsing needed. This replaces regex extraction, JSON prompting, and Pydantic validators — the schema enforcement is in the model.

### 5. Add persistent memory

The demo's "memory" is the message history — volatile and grows with every step. Production agents layer on:

- **Episodic memory:** summaries of past sessions retrieved by recency. The agent recalls prior relevant interactions.
- **Semantic memory:** a vector store (Chroma, Pinecone, pgvector) of documents or facts. Retrieved by embedding similarity at query time — this is the retrieval layer in RAG (see `01_rag_pipeline`).
- **Tool result caching:** cache deterministic tool calls (same query → same result) to avoid redundant API calls across steps.

### 6. Streaming responses

The demo waits for a complete LLM response before printing. Production UIs stream tokens. With Claude this means using `client.messages.stream()` and yielding `text` deltas while accumulating `tool_use` blocks until they're complete, then dispatching. The loop structure is the same.

### 7. Observability

Every step — the prompt, tokens used, tool called, latency, and model output — should be a structured trace. Claude's API returns token usage per response; log it. Standard options:

- **LangSmith / Langfuse** — purpose-built for LLM traces; shows the full chain as a tree.
- **OpenTelemetry** — integrates with existing APM stacks (Datadog, Grafana).

### 8. Handle reliability

Production needs:

- **Retry with backoff** on `anthropic.RateLimitError` and transient network failures.
- **Tool error feedback:** this demo already returns error strings as observations so Claude can self-correct. Make error messages specific — "expression 'foo' is not valid Python" is more useful than "Error: invalid syntax."
- **Max-step and cost guardrails:** `MAX_STEPS` is already here. Also track cumulative token count and abort if it exceeds a budget.
- **Prompt caching:** for long system prompts or repeated context (tool schemas, documents), use Claude's `cache_control` header to cache the prefix. Cuts cost and latency on long agentic chains. See Anthropic's [prompt caching docs](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching).

### 9. Safety and prompt injection

Giving Claude access to tools creates a surface for prompt injection — a malicious string in a tool result can instruct the agent to call unintended tools. Mitigations:

- **Tool allowlist:** unknown tool names are already rejected before execution.
- **Input validation:** before `eval(expression)`, the demo uses a restricted `eval` with no builtins. Extend this to reject `__import__`, `os.system`, and similar.
- **Sandboxed code execution:** any tool that runs arbitrary code should use E2B or Docker — isolated subprocess with no network access and CPU/memory limits.
- **Output filtering:** scan tool results for injected instructions before appending to message history.

### 10. When to use the raw loop vs. a framework

| Approach | When to use |
|---|---|
| Custom loop (this demo) | Learning mechanics, tight control, simple linear tasks |
| LangChain / LlamaIndex | Rich tool ecosystem, RAG pipelines, rapid prototypes |
| LangGraph | Non-linear flows, cycles, human-in-the-loop, branching logic |
| CrewAI / AutoGen | Multi-agent role-based collaboration |
| Claude tool-use API (this demo) | Production reliability, hosted model, parallel dispatch |

This demo is what every framework is doing under the hood. Once you've seen the raw loop, the abstractions are just named wrappers around the same steps.
