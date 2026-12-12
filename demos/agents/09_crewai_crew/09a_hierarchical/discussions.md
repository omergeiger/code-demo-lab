# Discussion Log — 09a CrewAI Hierarchical Crew

## 2026-06-02

### Topics covered
- Manager agent definition (implicit vs explicit)
- Hub-and-spoke session topology

### Key points

**Manager prompt is implicit.** No `Agent()` is defined for the manager. CrewAI auto-generates it internally with a built-in orchestrator system prompt. Its "tools" are the worker agents — delegating to the Researcher is a ReAct action for the manager, same as calling Wikipedia is a ReAct action for the Researcher. The prompt is hardcoded inside CrewAI; you don't see or control it directly.

**Topology is strictly hub-and-spoke.** All communication is mediated by the manager — workers never talk to each other. The session flow is always: manager delegates → worker executes → output returns to manager → manager decides next step. The manager accumulates all prior worker outputs in its conversation history, so by the time it delegates to the Critic it has already seen the research notes and the draft. This contrasts with sequential (09) where context flows directly between tasks via explicit `context=[]` wiring.

### Open questions / follow-ups
- How to inspect the auto-generated manager system prompt
- Behavior when the manager loops or misroutes on a weaker local model
