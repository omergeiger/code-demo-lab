# 07 - Pydantic AI Typed Agent

Extract a validated `StartupProfile` Pydantic model from unstructured text using the Pydantic AI agent framework.

**Model:** Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) via Anthropic API  
**Hardware:** API call (no local GPU required)  
**Framework:** pydantic-ai 1.x

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../../../.env.example ../../../.env   # repo-root .env; add your ANTHROPIC_API_KEY
```

The `.env` file holds one line:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Run

```bash
# Default input (built-in Mistral AI sample)
python run.py

# Custom input
python run.py "Acme AI, founded in 2021, raised a $50M Series A led by Sequoia..."

# Verbose: shows JSON schema sent to the model, token usage, and raw output
python run.py -v
```

### What to expect

No downloads required — the script makes a single Anthropic API call (~1-2 seconds).
Verbose mode prints the full JSON schema pydantic-ai sends to the model and the raw structured output before formatting.

---

## Model Background

### What problem pydantic-ai solves

LLM APIs return raw text or JSON blobs. Parsing them reliably requires boilerplate: prompt engineering for structure, `json.loads`, schema validation, retry logic on malformed output. Pydantic AI wraps all of this behind a typed interface: you declare `output_type=MyModel` and get back a validated Python object every time.

This sits one abstraction above the raw API (demo 03 — function calling) and below a full orchestration framework (demo 06 — LangGraph). It is the natural choice when the task is **structured extraction**: turning unstructured text into typed, validated data.

### Architecture

Pydantic AI uses the LLM's own tool-use / function-calling mechanism to guarantee structured output — it does not post-process raw text with a regex or a second prompt. The flow:

```
User prompt
  → Agent wraps it with a system prompt + JSON schema for output_type
  → LLM is forced to call a synthetic "output" tool with a schema-conforming argument
  → pydantic-ai validates the tool call arguments against the Pydantic model
  → Returns a typed Python object; retries automatically on validation failure
```

Key design decisions:
- **No string parsing** - structured output is enforced at the protocol level via tool use, not prompt tricks
- **Retries on validation failure** - if the model returns a malformed schema, pydantic-ai retries up to `retries` times
- **Dependency injection** - `RunContext[DepsT]` passes typed dependencies (DB connections, config) into tool functions without globals
- **Multi-provider** - swap `"anthropic:..."` for `"openai:..."`, `"ollama:llama3.2"`, or `"google-gla:gemini-2.5-flash"` with one string change

### pydantic-ai vs alternatives

| Approach | How structured output is guaranteed | Complexity |
|---|---|---|
| Raw API + json.loads | Not guaranteed — parse errors common | Low |
| Instructor (outlines) | Constrained decoding or tool use | Low-medium |
| **pydantic-ai** | **Tool-use protocol + Pydantic validation + retries** | **Low** |
| LangChain `.with_structured_output()` | Tool use or response_format | Medium |
| LangGraph | Graph state + structured outputs | High |

### When to use pydantic-ai

- **Structured extraction** from documents, emails, or API responses
- **Typed agent pipelines** where downstream code expects specific fields
- **Rapid prototyping** with validation guarantees before moving to LangGraph
- **Multi-provider** setups where you want to swap models without changing logic

Not the right fit when you need persistent graph state, complex conditional flows, or human-in-the-loop checkpoints — use LangGraph (demo 06) for those.

### Key knobs

- `output_type` - any Pydantic `BaseModel`; nested models, `list[...]`, `Optional`, `Literal` all work
- `retries` - how many times to retry on validation failure (default: 1)
- `system_prompt` - plain string or a callable `(RunContext) -> str` for dynamic prompts
- `model_settings` - pass `temperature`, `max_tokens`, etc.
