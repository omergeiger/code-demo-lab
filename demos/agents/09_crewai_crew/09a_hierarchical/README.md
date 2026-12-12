# 09a - CrewAI Hierarchical Crew

Same Researcher / Writer / Critic crew as demo 09, but with `Process.hierarchical`: a manager LLM decides at runtime which agent handles which task and in what order.

**Model:** `qwen2.5:7b` via local Ollama (manager and workers share the same model)  
**Framework:** crewai 1.x  
**Parent demo:** [09 - CrewAI Role-based Crew](../README.md)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default topic
python run.py

# Custom topic
python run.py "attention mechanism"

# Verbose: shows manager delegation decisions and agent internals
python run.py -v
```

---

## What changed from demo 09

Three diffs, nothing else:

**1. Tasks have no `agent=`**

In demo 09 every task is pre-assigned to one agent. Here the manager picks at runtime:
```python
# demo 09                          # demo 09a
Task(..., agent=researcher)   →    Task(...)   # no assignment
```

**2. Tasks have no `context=[]`**

In demo 09 context flow is wired explicitly. Here the manager decides what to pass and when:
```python
# demo 09                          # demo 09a
Task(..., context=[research_task]) →  Task(...)   # no wiring
```

**3. `Process.hierarchical` + `manager_llm` on the Crew**

```python
# demo 09
Crew(agents=[...], tasks=[...], process=Process.sequential)

# demo 09a
Crew(agents=[...], tasks=[...], process=Process.hierarchical, manager_llm=model)
```

## How the manager works

The manager is a CrewAI-generated agent that runs its own ReAct loop. Its "tools" are the worker agents — delegating to the Researcher is an action, just like calling Wikipedia is an action for the Researcher.

```
Manager sees: goal + all agent roles + all task descriptions
  → Thought: "I need research first"
  → Action: delegate to Research Analyst
  → Observation: (researcher's output)
  → Thought: "Now I need a draft"
  → Action: delegate to Technical Writer
  → Observation: (writer's output)
  → Thought: "Now review it"
  → Action: delegate to Editor and Fact-checker
  → Observation: (critic's output)
  → Final Answer: (assembled result)
```

The sequence is not declared — the manager infers it from the task descriptions and agent goals.

## Tradeoffs vs sequential

| | Sequential (09) | Hierarchical (09a) |
|---|---|---|
| Routing | Pre-declared in code | Manager decides at runtime |
| Determinism | Fixed order every run | Order can vary |
| Manager cost | None | Extra LLM calls for manager |
| Model requirement | Any model works | Manager needs strong reasoning |
| Best for | Known, fixed pipelines | Open-ended goals |

A stronger model as manager (e.g. `--model anthropic/claude-haiku-4-5-20251001`) is more reliable — local 7B models can occasionally misroute or loop.
