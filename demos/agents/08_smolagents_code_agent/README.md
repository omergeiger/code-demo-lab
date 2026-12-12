# 08 - smolagents CodeAgent

Analyze a sales CSV by giving a free-form task to a HuggingFace `CodeAgent`. The agent writes and executes Python (pandas, matplotlib) at each step rather than calling predefined tool schemas — the core difference from function-calling agents.

**Model:** `qwen2.5:7b` on local Ollama (default), or `Qwen/Qwen2.5-Coder-32B-Instruct` via the HuggingFace Inference API with `--backend hf` (free tier as of June 2026; availability changes)  
**Framework:** smolagents 1.x (HuggingFace)  
**Hardware:** local Ollama by default; `--backend hf` runs the model remotely (no local GPU needed)

> **Warning: this demo runs code the model writes, on your machine.** smolagents' default `LocalPythonInterpreter` runs it in-process and limits imports to an allowlist, but it is not a security boundary. For untrusted tasks use its Docker or E2B executors.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Default backend: local Ollama. Make sure it's running: `ollama run qwen2.5:7b`.

To use the HuggingFace Inference API instead (stronger model; your CSV and prompts are sent to Hugging Face):

1. Create a free account at [huggingface.co](https://huggingface.co)
2. Go to **Settings → Access Tokens → New token** — a Read token is sufficient
3. Put the token in `.env` (repo root or this directory):

```
HF_TOKEN=hf_...
```

4. Run with `--backend hf`. Having `HF_TOKEN` set does not switch the backend by itself.

## Run

```bash
# Default: generates synthetic sales_data.csv and analyzes it
python run.py

# Custom CSV
python run.py --csv /path/to/sales.csv

# Use the HuggingFace Inference API (needs HF_TOKEN)
python run.py --backend hf

# Show model selection, full task, and verbose agent internals
python run.py --verbose
```

Expected columns in a custom CSV: `date`, `product`, `units_sold`, `unit_price`, `revenue`.

## What to expect

On first run the script generates `sales_data.csv` (72 rows, 6 products × 12 months). The agent runs 2-4 steps, printing the Python code it writes and the interpreter output at each step. A bar chart is saved as `top_products.png`.

---

## Model Background

### smolagents and the Code Agent paradigm

smolagents is HuggingFace's lightweight agent library, released in late 2024 as the evolution of `transformers.agents`. Its central insight: **code is a better action representation than tool schemas**. The model interface is `InferenceClientModel` (smolagents >= 1.10).

#### Model-agnostic design

smolagents wraps any LLM provider behind a common interface. The agent loop is identical regardless of what's underneath:

| Class | Backend |
|---|---|
| `InferenceClientModel` | HuggingFace Inference API |
| `OpenAIServerModel` | Any OpenAI-compatible endpoint (Ollama, vLLM, etc.) |
| `LiteLLMModel` | 100+ providers via LiteLLM |
| `TransformersModel` | Local HuggingFace model via `transformers` |

This demo uses `InferenceClientModel` when `HF_TOKEN` is set, and falls back to `OpenAIServerModel` pointed at Ollama's local endpoint when it isn't.

The Ollama path uses `OpenAIServerModel` rather than `LiteLLMModel` because Ollama exposes an OpenAI-compatible REST endpoint natively at `localhost:11434/v1` — no extra dependency needed. `OpenAIServerModel` is the general pattern for any OpenAI-compatible server: vLLM, LM Studio, and Ollama all work by swapping `api_base` and `model_id`.

#### Function-calling vs. code-as-actions

| Dimension | Function-calling agent (demo 03) | CodeAgent (this demo) |
|---|---|---|
| Action representation | Structured JSON: `{"tool": "get_top_products", "args": {"n": 3}}` | Arbitrary Python: `df.groupby("product")["revenue"].sum().nlargest(3)` |
| Expressiveness | Limited to pre-registered tools | Full language: loops, comprehensions, imports, slicing |
| Setup cost | Must define a schema for every operation | No pre-registration; the interpreter is the tool |
| Debugging | Tool-call log | Executable code — you can run any step yourself |
| Best for | Well-scoped tasks with known operations | Open-ended analytical tasks, ad-hoc computation |

**Code execution is the loop, not a tool.** `CodeAgent` always writes and executes Python — unconditionally, at every step. The `tools=[]` parameter is for additional callables you want available inside the generated code (covered below); it has nothing to do with the execution mechanism itself. There is no way to use `CodeAgent` without code execution.

The tradeoff: code execution is a larger attack surface than a whitelist of named tools. smolagents mitigates this with `LocalPythonInterpreter`, which restricts imports to an explicit allowlist (`additional_authorized_imports`). That reduces mistakes; it is not a security boundary.

#### Tools

`CodeAgent(tools=[...])` accepts additional callable objects the agent can invoke from its generated code. Tools are defined with the `@tool` decorator, which derives the schema automatically from type hints and docstring:

```python
from smolagents import tool, CodeAgent

@tool
def get_stock_price(ticker: str) -> float:
    """Return the latest closing price for a stock ticker.

    Args:
        ticker: Stock symbol, e.g. 'AAPL'.
    """
    return 182.63  # real impl would hit an API

agent = CodeAgent(tools=[get_stock_price], model=model, ...)
```

The function is injected into the sandbox namespace. The agent calls it like any Python function in its generated code:

```python
price = get_stock_price("AAPL")
print(f"Apple closed at ${price}")
```

**Key distinctions from Anthropic function-calling:**

- **Schema derivation:** smolagents extracts name, description, and arg types from the decorator automatically. Anthropic requires a manually written JSON schema. smolagents is more convenient but gives up schema constraints (`enum`, `minimum`, `maximum`, etc.) — a sloppy docstring means a weak signal to the model.
- **Dispatch mechanism:** With Anthropic, the LLM returns a `tool_use` content block; your code dispatches it and validates args before anything runs. With smolagents, the LLM writes code that calls the tool directly — there is no framework chokepoint for validation.
- **Sandbox boundary:** The agent's generated code runs inside the `LocalPythonInterpreter` sandbox. Tool functions run *outside* it, with full process permissions. A tool that passes LLM-generated input to `os.system()` or a shell command is a real risk.

This demo passes `tools=[]` because the task only needs pandas and matplotlib, which are available as imports. Tools are the right addition when the agent needs to reach outside Python — an API call, a database query, a file system operation you want to control explicitly.

#### Architecture

A `CodeAgent` runs this loop:

```
while not done:
    prompt = system_prompt + memory + task
    code_snippet = LLM(prompt)          # agent writes Python
    output = interpreter.run(code_snippet)  # executes in sandbox
    memory.append(code + output)        # observation fed back
```

The LLM is guided by a system prompt that instructs it to produce clean, runnable Python ending in either a `print()` result or a `final_answer(value)` call. Steps are numbered and visible — you always see what the agent did.

#### Model: Qwen2.5-Coder-32B-Instruct

Qwen2.5-Coder (Alibaba, 2024) is a family of code-specialized LLMs built on the Qwen2.5 base. The 32B-Instruct variant is HuggingFace's recommended model for smolagents because it reliably generates syntactically correct, runnable Python.

| Variant | Params | Notes |
|---|---|---|
| Qwen2.5-Coder-1.5B | 1.5B | Edge/local; weaker multi-step reasoning |
| Qwen2.5-Coder-7B | 7B | Good Ollama local option |
| Qwen2.5-Coder-32B | 32B | Best code quality; used via HF Inference API |

Training: 5.5T tokens from code (GitHub, open-source repositories) plus general text. Instruction-tuned for chat/tool-use with RLHF.

#### Key practical considerations

- **Authorized imports:** `additional_authorized_imports` is a security allowlist, not an install trigger. Packages must already be installed in the venv. The parameter controls what the sandboxed interpreter permits to `import` at runtime — if a package is missing from the list, the agent gets an `ImportError` inside the sandbox even if the package is installed. Add every top-level package the agent may need.
- **Determinism:** Code agents are more deterministic than ReAct agents because each step produces executable artifacts you can inspect and re-run.
- **Token cost:** Each step appends the code + output to context. Long-running analyses with large DataFrames printed to stdout will exhaust the context window — use `df.head()` or `.to_string(max_rows=20)` in your task prompt.
- **Remote vs. local sandbox:** `LocalPythonInterpreter` (default) runs in-process. For untrusted agents, smolagents also supports `DockerSandbox` or `E2BSandbox` for true isolation.
- **Ollama fallback:** When `HF_TOKEN` is absent the script automatically uses `OpenAIServerModel` against Ollama's OpenAI-compatible endpoint (`localhost:11434/v1`). Default model: `qwen2.5:7b`. Start Ollama first: `ollama run qwen2.5:7b`.
