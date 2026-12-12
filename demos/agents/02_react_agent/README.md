# ReAct Agent with Tool Use

A minimal ReAct (Reason + Act) agent running entirely on a local Ollama model. No API keys. No cloud. Every step of the agent loop is printed so you can follow the reasoning.

**Model:** Any Ollama-hosted LLM (default: `llama3.2` 3B)  
**Hardware:** CPU or Apple Silicon MPS via Ollama  
**Tools:** `calculator`, `wikipedia`, `datetime`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default question (chains wikipedia + calculator)
python agent.py

# Custom question
python agent.py "How many years are left until the year 2050?"
python agent.py "What is 2 to the power of the number of planets in the solar system?"
```

More example questions are defined in the `EXAMPLE_QUESTIONS` array at the bottom of `agent.py` — each is commented with which tools it exercises.

## What to expect

No model downloads — Ollama manages that separately. Each step prints the model's raw `Thought / Action / Action Input` output followed by the tool's `Observation`. The loop continues until the model emits `Final Answer:` or hits the 10-step limit (~5–15s per step on CPU). The script exits with status 1 if it never reaches a final answer.

Calls run at temperature 0, so the same question gives the same trace on the same model. A fresh run of the default question on `llama3.2` looked up "Demographics of France" (69,081,996 inhabitants as of 1 January 2026), computed `round(sqrt(69081996), 0)` and answered **8312**. The number changes as Wikipedia's figure is updated. A 3B model still makes reasoning mistakes on some of the other example questions; the trace shows exactly where.

## Expect some runs to fail

Small local models (3B, 7B) are inconsistent: the same question can succeed in one run and fail in the next. That is part of what this demo shows. Measured on 2026-12-12 (Apple M2 Max, Ollama 0.40.19), correct answers out of runs:

| Example question | `02` on `llama3.2` (temperature 0) | `02a` on `qwen2.5:7b` (default sampling) |
|---|---|---|
| Square root of the population of France (default) | ✓ 2/2 | 2/3 |
| Who created the Linux kernel, and in what year? | ✓ 3/3 | ✓ 3/3 |
| 17 factorial divided by 16 factorial | ✓ 2/2 | ✓ 3/3 |
| Combined population of Paris and Berlin | ✗ 0/3 | ✗ 0/3 |
| How many years are left until the year 2050? | ✗ 0/3 | 1/3 |
| Area of a circle with radius = speed of sound | ✓ 1/1 | ✓ 3/3 |

At temperature 0, `02` gives the same trace every run, so repeating a run adds no information. The figures are a snapshot, not a benchmark: Wikipedia text changes, and so do models.

Typical ways a run goes wrong:

- **A number from memory.** The model uses a figure it remembers instead of the one it just looked up, or assumes the current year instead of calling `datetime`.
- **Numbers with thousands separators.** Wikipedia writes `2,047,602`; passed to the calculator as is, Python reads the commas as separators between values and the expression fails. The model may then retry the same expression until the step limit.
- **A misleading summary.** The tool returns only the start of an article, which may not contain the fact asked for.
- **A dropped tool call (`02a`).** `qwen2.5:7b` sometimes emits the no-argument `datetime` call in a form Ollama cannot parse; the reply comes back empty.

What the loop guarantees, even when the model fails:

- **Observations are real.** Every `Observation` comes from running a tool; the model cannot write one.
- **A failed run says so.** It stops and the script exits with status 1, instead of printing a confident answer: after the step limit in both demos, and after 3 failed steps in a row in `02a`.
- **The trace shows where it went wrong.** Every step is printed.

What helps: a larger model (see the model table below), or a hosted model with native tool use (see "Extending to Production").

---

## Model Background

### What problem ReAct solves

LLMs alone can reason but cannot act — they have no access to live data, tools, or computation. ReAct (Yao et al., 2022) interleaves *reasoning traces* (Thought) with *actions* (tool calls) and feeds the tool result back as an *observation*. This closed loop lets a model answer questions that require multiple steps, lookups, or calculations it couldn't do from weights alone.

ReAct is the foundation under most production agent frameworks (LangChain, LlamaIndex, AutoGPT). Understanding it at this level makes every higher-level abstraction transparent.

### The agent loop

```
User question
    │
    ▼
[LLM] → Thought: ...
         Action: tool_name
         Action Input: ...
    │
    ▼
[Tool executor] → Observation: result
    │
    ▼
[LLM again, with observation appended] → ... (repeat)
    │
    ▼
Final Answer: ...
```

The "memory" between steps is the conversation history — each observation is appended as a new message so the model sees the full trace.

### How tool invocation actually works

There is no magic. Tool calling is entirely prompt engineering:

1. **System prompt declares the tools** — name, signature, and expected format. This is the contract.
2. **Model emits structured text** — `Action: calculator` / `Action Input: sqrt(69)`. It's token prediction trained to follow instructions.
3. **Python parses that text** — `parse_response()` extracts the tool name and input via regex, then dispatches to the real function.
4. **Result is injected back as a message** — `Observation: 8311.5` appended to the conversation history.
5. **Repeat** until `Final Answer:` appears.

Only the loop produces observations. Left alone, a small model will happily write the whole chain in one reply — its own `Observation:` lines with invented tool results, then a confident `Final Answer:`. Three rules in this demo stop that:

- **Stop sequence:** the Ollama call passes `stop=["Observation:"]`, so generation ends where a tool result would begin.
- **Action wins:** if a reply has both an `Action` and a `Final Answer`, the loop runs the action and discards the rest. The model has not seen the tool result yet, so that answer is a guess.
- **Clean history:** only the accepted part of each reply goes into the conversation history, never an invented result.

The model never calls anything directly. It outputs text that the loop interprets as an instruction. The agent loop lives entirely in your Python code — the LLM is a text-in / text-out function.

Modern frameworks (LangChain, OpenAI function calling, Claude tool use) formalize this with JSON schemas and structured response types, but the underlying idea is identical.

### Why format matters

Because tool invocation is just text parsing, format slips break the loop. For example, `llama3.2` sometimes emits `Action: wikipedia(query="France")` with an empty `Action Input` instead of the two-line format. The parser accepts that form and takes the argument from the parentheses; other slips get an observation that restates the format. The system prompt is the contract; prompt engineering is what enforces it. Larger or instruction-tuned models are more reliable. Adding few-shot examples to the system prompt is the fastest fix when a model keeps slipping.

### Model variants

| Model | Params | Notes |
|---|---|---|
| `llama3.2` | 3B | Default. Fast, sometimes slips format |
| `llama3.1:8b` | 8B | Better multi-step reasoning |
| `mistral` | 7B | Strong instruction following |
| `gemma2:9b` | 9B | Good reasoning, Google-trained |
| `qwen2.5:7b` | 7B | Strong at math + tool use |
| `phi3.5` | 3.8B | Microsoft, punches above weight |

Switch with: `python agent.py "your question"` after editing `DEFAULT_MODEL` in `agent.py`, or pass `--model` if you extend the CLI.

Pull any model with: `ollama pull <model-name>`

### Wikipedia tool — title lookup, not search

The `wikipedia` tool calls `GET /api/rest_v1/page/summary/{title}` — it resolves a title to an article, it does **not** search. Wikipedia normalizes case and follows redirects, so `"population of France"` resolves to "Demography of France". But an arbitrary natural-language phrase like `"how many people live in France"` would 404.

For more robust retrieval, upgrade to Wikipedia's search API:
```
GET https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={query}
```
That returns ranked results you can pick from and then fetch.

### Practical considerations

- **Tool errors feed back:** a bad calculator expression returns `Error: ...` as the observation — the model can self-correct on the next step.
- **Context grows:** each step adds tokens. With small context windows (4K), long chains can truncate early history. Llama 3.2 has a 128K context, so not a concern here.
- **This is synchronous / single-threaded:** production agents parallelize tool calls and stream responses. This demo is intentionally sequential so every step is visible.

---

## Extending to Production

This demo deliberately exposes every layer in its simplest form. Here is what each layer becomes in a real system.

### 1. Replace prompt-engineered tool calling with native tool use

The fragility of text parsing is the first thing to fix. Every major hosted LLM now supports first-class tool definitions via JSON schema:

```python
tools = [{
    "name": "calculator",
    "description": "Evaluate a math expression.",
    "input_schema": {
        "type": "object",
        "properties": {"expression": {"type": "string"}},
        "required": ["expression"]
    }
}]
```

The model returns a structured `tool_use` block — no regex, no format slips. The loop logic stays the same; only the interface changes. Claude's tool use API and OpenAI's function calling both work this way. This eliminates the entire class of format-failure bugs seen with small local models.

When to stay with prompt engineering: local models that don't support structured output natively, or when you need full control over the reasoning trace format.

### 2. Make tools dynamic and self-describing

The hardcoded `TOOL_MAP` dict doesn't scale. The production pattern is a decorator-based registry where each tool carries its own schema:

```python
@tool(description="Search the web for current information.")
def web_search(query: str) -> str:
    ...
```

The registry auto-generates the tool list injected into the prompt or schema payload. Adding a tool means writing one function — no edits to the agent loop. Frameworks like LangChain, LlamaIndex, and Claude's SDK all use this pattern.

### 3. Upgrade the tools themselves

The demo tools are stubs or simple APIs. Real agent tools are:

| Demo tool | Production equivalent |
|---|---|
| `wikipedia(title)` | Tavily, SerpAPI, or Bing Search — ranked web results with snippets |
| `calculator(expr)` | A sandboxed Python subprocess or E2B code interpreter — handles arbitrary code, not just math |
| `datetime()` | Internal APIs, databases, CRMs, billing systems — anything behind an authenticated endpoint |

The agent loop doesn't care what a tool does — it just passes a string in and gets a string back. Swapping implementations requires no loop changes.

### 4. Add persistent memory

Conversation history alone is volatile and grows unboundedly. Production agents layer on:

- **Short-term scratchpad:** the message history in this demo — fine for a single session.
- **Episodic memory:** summaries of past sessions stored in a database, retrieved by recency or relevance. The agent can recall "last time you asked about X, we found Y."
- **Semantic memory:** a vector store (Chroma, Pinecone, pgvector) of documents, facts, or prior tool results. Retrieved by embedding similarity at query time — this is the retrieval layer in RAG.
- **Procedural memory:** learned tool-use patterns or user preferences persisted across sessions.

The simplest upgrade from this demo is to summarize the conversation at the end and store it, then inject the summary as context at the start of the next session.

### 5. Handle reliability

The demo assumes the model and tools always behave. Production needs:

- **Retry with backoff** on transient tool failures (network timeouts, rate limits).
- **Output validation** after parsing — confirm the extracted tool name exists before dispatching; return a structured error observation if not.
- **Max-step guardrail** is already here (`MAX_STEPS = 10`), but production also needs a wall-clock timeout and a cost budget (token count).
- **Fallback models** — if the primary model is unavailable or produces repeated format failures, route to a backup.

### 6. Parallelize tool calls

This demo executes one tool per step. Many real questions require independent lookups that could run concurrently:

```
Question: "Compare the population of France and Germany."
Step 1a: wikipedia("France")   ──┐
Step 1b: wikipedia("Germany")  ──┴── both run in parallel
Step 2:  calculator(...)
```

Claude and OpenAI both return multiple tool calls in a single response when the model determines they are independent. You run them concurrently, collect all observations, and inject them together before the next LLM call. This can cut latency by the number of parallel branches.

### 7. Stream responses

The demo waits for a complete LLM response before printing. Production UIs stream tokens as they arrive. With Ollama this means using `chat(..., stream=True)` and yielding chunks; with hosted APIs it's server-sent events. The agent loop structure is the same — you just accumulate the stream until you see a complete `Action:` block before dispatching.

### 8. Observability

A production agent without tracing is a black box. Every step — the prompt sent, tokens used, tool called, latency, and model output — should be logged as a structured trace. Standard options:

- **LangSmith / Langfuse** — purpose-built for LLM traces; shows the full chain as a tree, highlights where latency or cost concentrates.
- **OpenTelemetry** — generic distributed tracing; integrates with existing APM stacks (Datadog, Grafana).
- **Cost tracking** — token counts per step let you detect runaway loops and attribute costs to users or queries.

### 9. Safety and guardrails

Giving an LLM access to tools creates a surface for prompt injection — a malicious document in a tool result can instruct the agent to call unintended tools or exfiltrate data. Mitigations:

- **Tool allowlisting:** the agent can only call tools declared in the registry; unknown tool names are rejected before execution.
- **Input validation:** before executing `calculator(expression)`, check the expression is safe (no `__import__`, no `os.system`). The demo already uses a restricted `eval` with no builtins.
- **Sandboxed code execution:** any tool that runs arbitrary code should run in an isolated subprocess or container (E2B, Docker) with no network access and a CPU/memory cap.
- **Output filtering:** scan tool results for injected instructions before feeding them back to the model.

### 10. When to use a framework

Rolling your own loop (as this demo does) is the right starting point for understanding mechanics. The tradeoff:

| Approach | When to use |
|---|---|
| Custom loop (this demo) | Learning, tight control, simple linear chains |
| LangChain / LlamaIndex | Rich tool ecosystem, RAG pipelines, quick prototypes |
| LangGraph | Complex non-linear flows, cycles, human-in-the-loop, branching |
| CrewAI / AutoGen | Multi-agent collaboration, role-based task decomposition |
| Claude tool use API | Production, reliability, no regex parsing, hosted model |

The custom loop taught you what every framework is actually doing. Once you've seen the raw loop, the framework abstractions are just named wrappers around the same steps.
