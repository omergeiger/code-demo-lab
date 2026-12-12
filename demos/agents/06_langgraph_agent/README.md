# 06 — LangGraph Stateful Agent

A self-correcting Q&A agent built with LangGraph. The agent answers a question, evaluates its own answer, and loops back to revise if the answer is insufficient — up to a configurable maximum.

**Model:** llama3.2 (3B parameters) via Ollama  
**Hardware:** CPU or Apple MPS (Ollama handles device placement automatically)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ollama must be running with llama3.2 pulled:

```bash
ollama pull llama3.2
```

## Run

```bash
# Default question
python agent.py

# Custom question
python agent.py "What is the difference between bagging and boosting?"

# Show graph internals (node inputs/outputs, routing decisions)
python agent.py -v

# Different model
python agent.py --model qwen2.5:7b "Explain backpropagation."
```

## What to expect

No downloads — Ollama serves the model locally. Each run makes 2–6 LLM calls (one generate + one evaluate per attempt, up to 3 attempts). Typical wall time on CPU: 15–40 s depending on answer length and number of revision cycles.

---

## Background: LangGraph

### What problem it solves

Most agent loops are implemented as plain Python `while` loops: call LLM → parse output → call tool → repeat. This works for simple chains but breaks down when you need branching logic, shared mutable state across many nodes, cycles that terminate on a condition, or human-in-the-loop pause points. LangGraph gives you all of these through a formal graph abstraction built on top of LangChain.

### Core abstractions

| Abstraction | What it is |
|---|---|
| `StateGraph` | A directed graph where each node receives the full shared state and returns a (partial) update to it |
| `TypedDict` state | The typed shared memory passed between every node; nodes read from it and return dicts that are merged back in |
| Nodes | Pure functions `(state) → partial_state`; each does one job (generate, evaluate, retrieve, etc.) |
| Edges | Fixed transitions between nodes (`add_edge`) |
| Conditional edges | `add_conditional_edges(source, router_fn, {label: target})` — the router inspects state and returns a label |
| `compile()` | Validates the graph and returns a `Runnable` that can be invoked, streamed, or batched |

### Why graph-based over a loop

A plain loop encodes logic in the control flow of Python code — the branching is implicit. A StateGraph makes it explicit and declarative: you can visualize it, serialize it, add breakpoints, and compose sub-graphs. LangGraph also supports **persistence** (checkpointing state to a database) and **human-in-the-loop** (suspending at a node until a human approves), which are impossible to add cleanly to an ad-hoc loop.

### This demo's graph

```
[generate] ──► [evaluate] ──► conditional edge
                                 "revise"  ──► [generate]   ← cycle
                                 "done"    ──► END
```

- **generate**: constructs a prompt (optionally including prior feedback), calls the LLM, writes `answer` to state
- **evaluate**: asks the LLM to judge the answer; writes `feedback` to state (empty string = satisfied)
- **route**: reads `feedback` and `attempts`; returns `"done"` if feedback is empty or max attempts reached, else `"revise"`

### LangGraph vs alternatives

| Framework | Paradigm | State model | Cycles |
|---|---|---|---|
| LangGraph | Explicit state machine | TypedDict, persisted | Yes |
| LangChain LCEL | Linear / branching chains | Implicit | No |
| CrewAI | Role-based crews | Agent memory | Via tasks |
| Custom pipeline (demo 05) | Python functions | Local variables | Manual |

### Practical notes

- **Streaming**: replace `app.invoke()` with `app.stream()` to yield state updates node-by-node — useful for UI progress.
- **Persistence**: pass a `checkpointer` (e.g. `SqliteSaver`) to `compile()` to resume interrupted runs.
- **Subgraphs**: a compiled graph is itself a valid node, enabling hierarchical multi-agent architectures.
- **Visualization**: `app.get_graph().draw_mermaid()` outputs a Mermaid diagram of the topology.
