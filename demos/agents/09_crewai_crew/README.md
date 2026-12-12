# 09 - CrewAI Role-based Crew

Run a Researcher → Writer → Critic multi-agent pipeline using CrewAI's declarative API: agents defined by role/goal/backstory, tasks with explicit context chaining, orchestrated by a sequential `Crew`.

**Model:** Any Ollama-compatible or Anthropic model, chosen by a `provider/model` string (e.g. `ollama/qwen2.5:7b`)  
**Default:** `qwen2.5:7b` via local Ollama (no API key required)  
**Framework:** crewai 1.x

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If you want to use an Anthropic model:
```bash
cp ../../../.env.example ../../../.env   # repo-root .env; add your ANTHROPIC_API_KEY
```

## Run

```bash
# Default topic (transformer architecture) with local Ollama
python run.py

# Custom topic
python run.py "attention mechanism"

# Use an Anthropic model instead
python run.py --model anthropic/claude-haiku-4-5-20251001

# Show agent internals (CrewAI verbose mode)
python run.py -v
```

### What to expect

`pip install` takes ~2-3 minutes (CrewAI has many dependencies). The model string `ollama/qwen2.5:7b` requires Ollama running locally with `qwen2.5:7b` pulled. The crew runs three sequential tasks (~30-90 seconds on CPU depending on model). The Critic's objections are printed to stdout; the written draft is saved to `report_<topic>.md` in the current directory.

---

## Model Background

### What problem CrewAI solves

Building a multi-agent pipeline imperatively means you are the orchestrator: you write each `llm()` call, explicitly pass outputs between agents, manage routing, and handle retries. Compare demo 05 — four hand-wired calls with explicit string passing between them.

CrewAI lifts this to a declarative layer. You define:
- **What each agent is** (`role`, `goal`, `backstory`) — not how it runs
- **What each task requires** (`description`, `expected_output`, `context`) — not how to wire it

The `Crew` handles sequencing, context injection, and output chaining. The same crew object can be re-run on a different topic by changing `kickoff(inputs={"topic": ...})` — no code changes needed.

### The abstraction stack

Every `crew.kickoff()` call fires six layers:

```
6. kickoff(inputs)         — template interpolation, hands off to Crew
5. Crew                    — sequences tasks, injects context between them
4. Task                    — declares the contract (description, expected_output, context)
3. Agent                   — assembles system prompt from role/goal/backstory + tool schemas
2. ReAct loop              — Thought → Action → Observation → ... → Final Answer
1. CrewAI LLM → Ollama/API — routes the provider/model string to the right provider
```

The LLM call is six layers down. You only touch layer 6.

### What runs inside each agent (the ReAct loop)

Before an agent starts, CrewAI assembles a system prompt:

```
You are Research Analyst.
Your goal: Gather and organize factual information about transformer architecture.
Background: You are a meticulous research analyst...

Tools available:
  Wikipedia Search: Fetch the Wikipedia article summary...
    Input schema: {"query": {"type": "string"}}

Use this format:
  Thought: ...
  Action: Wikipedia Search
  Action Input: {"query": "..."}
  Observation: (tool result)
  ...
  Final Answer: ...
```

Then the loop runs:
1. Call LLM with the assembled prompt
2. Parse response for `Action:` / `Action Input:`
3. If found: execute the Python function, append `Observation:`, go to 1
4. If `Final Answer:` found: extract it, end loop

`max_iter` (default 25) caps the loop. This is the same loop demo 02 builds manually — CrewAI runs it automatically.

### Inspecting the constructed prompt

`verbose=True` shows the ReAct chain (Thoughts/Actions/Observations) but not the raw assembled system prompt.

Recent CrewAI versions (tested with 1.15) call Ollama through their own provider and do not install LiteLLM, so the LiteLLM debug switches below only work if you install it yourself (`pip install litellm`) and CrewAI routes calls through it:

```python
import litellm
litellm.set_verbose = True
```

Or before running:
```bash
LITELLM_LOG=DEBUG python run.py
```

### Context passing between tasks

What crosses task boundaries is only the `Final Answer` — not the agent's internal reasoning chain. When the Writer runs, it receives the Researcher's structured notes (the Final Answer), not the Researcher's tool calls or intermediate thoughts. The ReAct internals are discarded after the Final Answer is extracted.

Context is scoped by `context=[]` on each task:
- `write_task` has `context=[research_task]` — Writer sees Researcher's output
- `critique_task` has `context=[write_task]` — Critic sees Writer's output only, not the original research notes

To give the Critic access to the research notes as well: `context=[research_task, write_task]`.

### Communication topologies

`context=[]` lets you construct any DAG of information flow within a fixed execution order:

- **Linear chain** (this demo): A→B→C, each task sees only the previous one
- **Fan-in**: `context=[task_A, task_B]` — two tasks converge into one
- **Broadcast**: task A's output in every downstream task's context — shared base
- **Skip connection**: `context=[task_A]` on task C, bypassing B

What is not supported in sequential mode: cycles (task B cannot feed back into task A) and conditional branching (all tasks always run). For those, use LangGraph (demo 06).

### Agent-task relationships

Each task has exactly one designated agent via `agent=`. One task, one agent. The many-to-many direction that is allowed: one agent assigned to multiple tasks. Two agents with the same `role` are independent instances — separate context windows, separate ReAct loops. Role is a string in the system prompt, not a shared identity.

### Memory

By default, memory is per-agent-instance and lives only for the duration of that task's execution. `Crew(memory=True)` enables a shared external store (backed by ChromaDB, installed as a dependency) that all agents can read and write across the crew's lifetime — but it is a store they query, not a shared context window.

### Process modes

- `Process.sequential` (this demo): tasks run in list order, each receiving prior outputs via `context`. Simple and predictable.
- `Process.hierarchical`: a manager LLM dynamically routes tasks to worker agents at runtime. The manager runs its own ReAct loop where the "tools" are the worker agents. No `agent=` on tasks — the manager assigns them. Better for open-ended goals where the sequence isn't known upfront; requires a capable model as manager. See demo 09a.

### CrewAI vs alternatives

| Approach | Who orchestrates | How agents are defined | Supports cycles |
|---|---|---|---|
| **Demo 05 (hand-wired)** | You | System prompts as strings | Manual |
| **CrewAI sequential (this demo)** | Framework | role/goal/backstory objects | No |
| **CrewAI hierarchical (demo 09a)** | Manager LLM | role/goal/backstory objects | No |
| LangGraph (demo 06) | Framework (graph) | Node functions + typed state | Yes |
| smolagents (demo 08) | Framework | Code-generating agent | No |

### smolagents vs CrewAI

These two answer different questions entirely:

- **smolagents** — *"How should a single agent take actions?"* Its answer: write code instead of calling tool schemas.
- **CrewAI** — *"How should multiple agents collaborate?"* Its answer: assign roles and chain tasks declaratively.

| Dimension | smolagents (demo 08) | CrewAI (this demo) |
|---|---|---|
| **Agent count** | Single agent | Multiple agents (Researcher, Writer, Critic) |
| **Action model** | Writes & executes Python at every step | ReAct loop: Thought → tool call → Observation |
| **What you define** | Task prompt + authorized imports | Agent roles + task contracts + context graph |
| **Orchestration** | None - one agent does everything | Framework sequences tasks, injects prior outputs |
| **Abstraction level** | Low - you see every line of code the agent writes | High - declarative, framework owns the wiring |
| **Best for** | Open-ended computation/analysis | Structured pipelines with distinct expertise |

**The key insight per framework:**

smolagents: *code is a better action space than tool schemas.* Instead of pre-registering a `get_top_products` tool, the agent writes `df.groupby("product")["revenue"].sum().nlargest(3)`. The Python interpreter is the universal tool.

CrewAI: *role identity shapes behavior.* Giving an LLM a `backstory` of "meticulous research analyst" produces measurably different output than giving it "creative writer." The framework packages this persona-plus-task contract and handles the plumbing between agents.

Use **smolagents** when the problem is a single open-ended analytical or computational task. Use **CrewAI** when it naturally decomposes into distinct expert roles with a fixed sequence (research → draft → critique, spec → implement → review).

### When to use CrewAI

- **Structured pipelines** with well-defined roles and a fixed task sequence
- **Rapid prototyping** of multi-agent workflows without orchestration boilerplate
- **Team-style problems** where distinct expertise genuinely helps (researcher/writer/reviewer)

Not the right fit when you need conditional branching, cycles, or persistent graph state — use LangGraph (demo 06) for those.

### Key knobs

- `process` - `Process.sequential` or `Process.hierarchical`
- `context` on tasks - controls which prior task outputs are injected
- `tools` on agents - any `@tool`-decorated function or `BaseTool` subclass
- `memory=True` on `Crew` - enables cross-run shared memory via ChromaDB
- `max_iter` on agents - limits ReAct loop iterations (default: 25)
- `manager_llm` on `Crew` - required for hierarchical mode; can be a stronger model than the workers
