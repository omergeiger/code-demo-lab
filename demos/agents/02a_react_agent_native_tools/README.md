# ReAct Agent with Native Tool Calling

The same ReAct agent as `02_react_agent`, upgraded to use Ollama's native structured tool calling. No system prompt engineering. No regex parsing. Tools are declared as JSON schemas; the model returns typed `tool_use` blocks directly.

**Model:** `qwen2.5:7b` (7B, Qwen 2.5 — fine-tuned for tool use)  
**Hardware:** CPU or Apple Silicon MPS via Ollama  
**Tools:** `calculator`, `wikipedia`, `datetime`

## Setup

```bash
ollama pull qwen2.5:7b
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

Each step prints the tool name, its arguments (as a typed dict), and the observation. No `Thought:` / `Action:` text — the model communicates via structured blocks, not prose. The loop ends when the model returns a response with no tool calls (~5–15s per step on CPU).

The loop stops and the script exits with status 1 when there is no reliable answer: after 3 failed steps in a row (tool errors or empty replies), or after 10 steps. Without that guard, a model whose tool keeps failing tends to "do the math itself" and answer anyway.

In fresh runs of the default question, the agent usually looked up "Demographics of France" (69,081,996 inhabitants as of 1 January 2026) and answered **8312**. Sampling is left at the default, so traces vary between runs, and a 7B model sometimes still prefers a remembered figure over the one it just looked up (1 run in 3 answered with ~67 million). The tool descriptions tell it to use only numbers from the question or a tool result.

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
[LLM] → tool_use block: {name, arguments}
    │
    ▼
[Tool executor] → tool result: observation string
    │
    ▼
[LLM again, with observation appended] → ... (repeat)
    │
    ▼
text response (no tool_use block) = Final Answer
```

The "memory" between steps is the conversation history — each observation is appended as a new message so the model sees the full trace.

### How tool invocation actually works

Tools are declared as JSON schemas and passed directly to `chat()`. The model is fine-tuned to respond with a structured `tool_use` block when it needs a tool — no system prompt, no regex:

1. **`TOOLS` list declares the contract** — name, description, and parameter schema. Passed as `tools=TOOLS` to `chat()`.
2. **Model returns a `tool_use` block** — `response.message.tool_calls` is a list of structured objects, each with `.function.name` (string) and `.function.arguments` (typed dict). No text parsing.
3. **Python dispatches directly** — `TOOL_MAP[name](**args)` — the arguments are already the right types.
4. **Result is injected as a `tool` role message** — `{"role": "tool", "content": observation}` appended to history.
5. **Repeat** until the model returns a response with no `tool_calls` — that text is the final answer.

Two things live in the tool code, not the model: the calculator gets Python's `math` module plus `round`, `abs`, `min`, `max`, `int` and `float`, and every failure (unknown tool, wrong arguments, bad expression) comes back as an `Error: ...` observation the model can react to, instead of crashing the loop.

**Why not temperature 0?** Demo 02 uses temperature 0 for repeatable traces. Here, with `qwen2.5:7b` on Ollama, temperature 0 makes the model emit the no-argument `datetime` call in a form Ollama cannot parse: the call is silently dropped and the reply comes back empty. Default sampling avoids it.

Compare to `02_react_agent`: the loop structure is identical. The only difference is replacing the system prompt + `parse_response()` regex with a schema declaration + `response.message.tool_calls`. The model still never calls anything directly — it emits a structured instruction that your Python executes.

### Why native tool calling eliminates format issues

In `02_react_agent`, `llama3.2` occasionally emitted `Action: calculator(expression)` instead of `Action: calculator`, breaking the regex parser. That class of bug is gone here: `qwen2.5:7b` was explicitly fine-tuned on tool-use benchmarks and emits valid JSON arguments reliably. The schema is the contract; the model was trained to honor it, not just instructed to at inference time.

### Model variants

Models must support native tool calling (function-calling fine-tune). Not all Ollama models do.

| Model | Params | Tool calling | Notes |
|---|---|---|---|
| `qwen2.5:7b` | 7B | Yes | Default. Best tool-use reliability locally |
| `llama3.1:8b` | 8B | Yes | Meta added native tool use in 3.1 |
| `llama3.2` | 3B | Yes | Fast; less reliable than 7B+ |
| `mistral` | 7B | Partial | Newer versions only |
| `phi3.5` | 3.8B | Yes | Microsoft, compact and capable |
| `gemma2:9b` | 9B | No | Not tool-use fine-tuned |

Switch with: `python agent.py "your question"` after editing `DEFAULT_MODEL` in `agent.py`.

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

### 1. Move to a hosted model (Claude or OpenAI)

This demo already uses native tool calling — the next reliability upgrade is moving from a local model to a hosted API. Claude's tool use API and OpenAI's function calling use the same JSON schema pattern as this demo. The loop code is identical; you swap the `ollama.chat()` call for the SDK client.

The hosted advantage: the model is larger, more consistently trained on tool-use data, and the API guarantees a valid `tool_use` block or a clean text response — no edge cases from smaller local models.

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

The demo waits for a complete LLM response before printing. Production UIs stream tokens as they arrive. With Ollama this means using `chat(..., stream=True)` and yielding chunks; with hosted APIs it's server-sent events. The agent loop structure is the same — you accumulate the stream until you have a complete `tool_use` block, then dispatch.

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
