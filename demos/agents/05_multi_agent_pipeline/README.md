# Multi-Agent Pipeline

A 4-stage multi-agent pipeline that researches a topic and produces a reviewed, revised briefing report: **Researcher → Writer → Critic → Writer (revision)**.

**Model:** qwen2.5:7b — 7B parameter instruction-tuned model, runs fully locally via Ollama  
**Hardware:** CPU or MPS (Apple Silicon); expect ~30–90s per run depending on hardware

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ensure Ollama is running and the model is pulled:
```bash
ollama pull qwen2.5:7b
```

## Run

```bash
# Default topic (transformer architecture)
python pipeline.py

# Custom topic
python pipeline.py "federated learning"
python pipeline.py "RISC-V"

# Show agent internals (Wikipedia source, intermediate drafts)
python pipeline.py "quantum computing" --verbose

# Use a different local model
python pipeline.py "attention mechanism" --model llama3.2
```

## What to expect

Pull the model first (`ollama pull qwen2.5:7b`, ~4.7 GB); Ollama does not download it on demand. Each pipeline run takes 30–90s on Apple Silicon. You'll see four numbered steps, the Critic's objections printed to stdout, and a saved `report_<topic>.md` in the current directory.

---

## Background: Multi-Agent Systems

### Why multiple agents instead of one?

A single LLM prompted to "research, write, then review" has a systematic blind spot: it tends to agree with its own output. Self-critique requires the model to simultaneously hold two conflicting goals — defend what it wrote and find its flaws — and models generally fail at this. A separate Critic agent with an explicit "find problems" persona doesn't have a stake in the draft and produces more actionable objections.

More broadly, multi-agent architectures earn their complexity in specific scenarios:

| Scenario | Why multiple agents help |
|----------|--------------------------|
| Critique / revision loops | Separate Critic can't rationalize away its own mistakes |
| Parallel specialization | Agents fan out on different subtasks simultaneously |
| Role-specific tool access | Researcher gets search; Writer gets none — reduces confusion |
| Long context pipelines | Each agent works within a focused context window |
| Conflicting perspectives | Advocate + Skeptic agents argue both sides genuinely |

For simple sequential tasks (research then write), a single agent is often sufficient. The value becomes visible when the pipeline includes a review stage with genuine disagreement.

### Architecture of this pipeline

```
Wikipedia API
     ↓
 Researcher  (system prompt: extract structured notes)
     ↓ notes
   Writer    (system prompt: write markdown briefing)
     ↓ draft
   Critic    (system prompt: find flaws, quote offending sentences)
     ↓ objections
   Writer    (system prompt: revise to address each objection)
     ↓
 report.md
```

Each agent is a stateless LLM call with a distinct system prompt. "Memory" between agents is explicit: the output of one becomes part of the input to the next. There is no shared state, no hidden context — the handoffs are just string concatenation.

### Agent communication patterns

Three common patterns in production multi-agent systems:

**Sequential (this demo):** Output of agent N feeds input of agent N+1. Simple, predictable, easy to debug. Limited by the weakest link in the chain.

**Parallel fan-out:** Multiple agents work on different subtasks simultaneously, then a synthesizer merges results. Faster for independent subtasks (e.g., two researchers covering different angles).

**Hierarchical / orchestrator-worker:** A planner agent breaks a goal into subtasks and assigns them to specialist agents. Used in systems like AutoGPT and CrewAI flows.

### qwen2.5:7b

Alibaba's Qwen 2.5 series are instruction-tuned transformer models trained on 18T tokens of multilingual data with strong coverage of code, math, and technical English. The 7B variant fits in ~4.7 GB quantized (Q4) and runs on consumer hardware.

| Variant | Params | VRAM (Q4) | Notes |
|---------|--------|-----------|-------|
| qwen2.5:3b | 3B | ~2 GB | Fast, weaker at multi-step reasoning |
| qwen2.5:7b | 7B | ~4.7 GB | Good balance for agent tasks |
| qwen2.5:14b | 14B | ~9 GB | Better instruction following, slower |
| qwen2.5:72b | 72B | ~45 GB | Near-frontier quality locally |

qwen2.5:7b handles structured output and role-following well, making it suitable for agent pipelines where each agent must adhere to a specific output format.

### Multi-agent frameworks

This demo implements the pipeline directly in ~100 lines without a framework. Production systems often use:

- **CrewAI** — high-level: define `Agent`, `Task`, `Crew`; handles orchestration and swaps model backends via a `provider/model` string
- **LangGraph** — graph-based stateful flows; better for loops, branching, and human-in-the-loop
- **AutoGen** — Microsoft's conversational multi-agent framework; agents message each other in a chat loop
- **Swarm** (OpenAI) — lightweight handoff-based orchestration; agents transfer control explicitly

The framework abstracts the string plumbing shown here, but the underlying mechanics are identical: each agent is a system prompt + context window.
