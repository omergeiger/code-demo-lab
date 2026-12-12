# Demo 02 - Anthropic SDK Basics

A multi-turn streaming chat demo using the Anthropic Python SDK. The assistant runs an agentic tool-use loop with a safe arithmetic calculator and prints per-session token cost at exit.

---

## Prerequisites

- Python 3.9+
- An Anthropic API key (get one at console.anthropic.com)
- `git` (to clone this repo)

---

## Setup

### 1. Create and activate a virtual environment

```bash
cd demos/ai_providers/02_anthropic_sdk_basics
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt` installs:
- `anthropic` - the official Anthropic Python SDK
- `python-dotenv` - loads `.env` variables at startup

### 3. Configure your API key

Create a `.env` file at the repo root (a `.env` in this folder also works and takes precedence):

```bash
cp ../../../.env.example ../../../.env
```

Then add your key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

The script loads this automatically via `load_dotenv()` at startup. Never commit your `.env` file.

---

## Running the demo

```bash
python chat.py
```

Type a message and press Enter. Type `exit` to end the session.

---

## What to expect

On startup you will see:

```
Anthropic SDK basics demo - streaming multi-turn chat with tool use
Type 'exit' to quit.
```

Then a prompt loop:

```
You: What is 1234 * 5678?
Claude: [tool: calculator({'expression': '1234 * 5678'}) -> 7006652]
Claude: 1234 times 5678 equals 7,006,652.

You: Summarize what we discussed.
Claude: You asked me to multiply 1,234 by 5,678. The result is 7,006,652.

You: exit

--- Session stats ---
Input tokens:  312  ($0.000312)
Output tokens: 47   ($0.000235)
Total cost:    $0.000547
```

Key behaviors to observe:

- **Streaming text** - Claude's response prints token-by-token as it is generated.
- **Tool use loop** - When Claude decides to call the calculator, the script executes the tool locally, sends the result back, and Claude continues. This may repeat multiple times before Claude gives a final answer.
- **Tool output** - Inline `[tool: calculator(...) -> ...]` lines show each tool call and its result.
- **Session cost** - On exit, cumulative input/output token counts and dollar cost are printed.

---

## How the code works

### Client setup

```python
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
```

The SDK reads `ANTHROPIC_API_KEY` from the environment. `load_dotenv()` at the top of the file ensures `.env` is loaded first.

### Streaming

```python
with client.messages.stream(model=MODEL, max_tokens=1024, tools=TOOLS, messages=messages) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
    response = stream.get_final_message()
```

`stream.text_stream` is an iterator that yields text tokens as they arrive. `get_final_message()` blocks until the stream is complete and returns the full response object including `usage` statistics.

### Agentic tool-use loop

```python
while True:
    # ... stream and get response ...
    if response.stop_reason != "tool_use":
        break
    # execute tools and append results, then loop
```

Claude signals it wants a tool by returning `stop_reason == "tool_use"`. The script executes all requested tools, appends the results to `messages`, and calls the API again. This continues until `stop_reason` is something else (typically `"end_turn"`).

### Safe calculator

The calculator uses Python's `ast` module to parse the expression into a syntax tree, then a custom `_eval_node()` function that only handles safe numeric operations (`+`, `-`, `*`, `/`, `**`, unary `-`). It never calls Python's built-in `eval()`, so arbitrary code execution is not possible.

---

## Model background

### Architecture highlights

Claude is a large language model trained by Anthropic using Constitutional AI (CAI) - a training methodology that incorporates AI feedback to align model behavior with helpful, harmless, and honest principles. Unlike RLHF-only approaches, CAI uses a set of constitutional principles to guide the model's self-critique during training.

Key architectural characteristics:
- **Context window** - Claude models support large context windows (200K-1M tokens depending on tier), enabling long document analysis and extended multi-turn conversations.
- **Tool use (function calling)** - The model can output structured `tool_use` blocks that your application interprets and executes. Results are fed back into the conversation as `tool_result` blocks.
- **Streaming** - Responses are streamed token-by-token, enabling low-latency UIs and progressive display of long outputs.
- **Vision** - Most Claude models accept image inputs alongside text.

### Key concepts

| Concept | Description |
|---|---|
| `messages` array | The entire conversation history. Each element has a `role` (`user` or `assistant`) and `content` (string or list of blocks). |
| `stop_reason` | Why the model stopped: `end_turn` (natural finish), `tool_use` (model wants to call a tool), `max_tokens` (hit the limit), `stop_sequence` (custom stop string matched). |
| `tool_use` block | A structured output block with `id`, `name`, and `input` (the parsed arguments). The `id` is used to correlate the `tool_result` you send back. |
| `usage` | Token counts on every response: `input_tokens` (everything sent, including the conversation history) and `output_tokens` (only the new response). |
| `max_tokens` | Hard cap on how many output tokens Claude will generate in a single call. Must be set on every request. |

### Practical considerations

- **Conversation cost grows with history** - Because the full `messages` array is sent on every turn, input token cost grows with conversation length. For production use, consider summarizing or pruning old turns.
- **Tool definitions count as input tokens** - The tool JSON schemas are part of the prompt and are billed as input tokens on every request.
- **`tool_use` and `tool_result` must be paired** - If you append an `assistant` message containing a `tool_use` block, the next `user` message must contain a matching `tool_result` block (matched by `tool_use_id`). Sending an unpaired tool result returns a validation error.
- **Streaming and tool use** - When streaming, text tokens flow through `stream.text_stream` but the `tool_use` block itself is only available after `get_final_message()`. The demo handles this by printing streamed text and then checking `response.stop_reason` after the stream closes.
- **Rate limits** - The Anthropic API has per-minute token limits by tier. The Haiku tier used in this demo has lower limits than Sonnet or Opus.

---

## Model variants

| Model | Model ID | Context window | Input ($/1M tokens) | Output ($/1M tokens) | Best for |
|---|---|---|---|---|---|
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | 200K | $1.00 | $5.00 | High-volume, cost-sensitive tasks; fast responses; this demo |
| Claude Sonnet 4.6 | `claude-sonnet-4-6` | 1M | $3.00 | $15.00 | Balanced capability and cost; most production workloads |
| Claude Opus 4.8 | `claude-opus-4-8` | 1M | $5.00 | $25.00 | Complex reasoning, long-horizon agents, highest capability |
| Claude Fable 5 | `claude-fable-5` | 1M | $10.00 | $50.00 | Most demanding reasoning; frontier capability |

To switch models in this demo, change the `MODEL` constant at the top of `chat.py`. Note that the pricing constants (`INPUT_COST_PER_TOKEN`, `OUTPUT_COST_PER_TOKEN`) must be updated to match the selected model for accurate session cost reporting.
