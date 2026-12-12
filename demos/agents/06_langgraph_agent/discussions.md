# Discussion Log — LangGraph Stateful Agent

## 2026-05-25

### Topics covered
- Code walkthrough (full, top-to-bottom)

### Key points

**AgentState (TypedDict)**
Shared memory passed through every node. Nodes receive the full state and return a partial update; LangGraph merges it back. `feedback` is the cycle driver — empty means satisfied, non-empty means revise. No message history accumulates; each LLM call is stateless and context is reconstructed manually by injecting feedback into the prompt.

**Node factories**
Closure pattern used to bind `llm` and `verbose` into plain `(state) → state` functions that LangGraph can call. `attempts` is incremented in `generate`, not `evaluate`, so `route` sees the updated count when it runs. Both generate and evaluate use the same `llama3.2` instance — no separate judge model. Evaluate parsing is intentionally brittle (string matching on DONE/REVISE); a production version would use structured output.

**route**
Pure function, no LLM call. Returns `"done"` if feedback is empty or max attempts reached, else `"revise"`. LangGraph maps those labels to node targets via the dict in `add_conditional_edges`.

**build_graph**
`StateGraph(AgentState)` binds the schema. `compile()` validates and freezes the topology. Fixed edge generate→evaluate; conditional edge evaluate→(generate or END) via route.

**main / streaming loop**
`app.stream()` yields `{node_name: state_update}` after each node — the only way to capture intermediate answers and feedback without changing the state schema. `app.invoke()` would return only the final state. `current_answer` is stashed on each generate step, paired with feedback on each evaluate step to build the round log.

**Production generalization**
- Evaluator output is free text parsed by string match — brittle under load. Fix: structured JSON output so model is forced to return `{"verdict": "done"|"revise", "reason": "..."}`.
- No observability beyond `-v` stdout. Production needs LangSmith (native LangGraph tracing) or OpenTelemetry spans per node — input state, output state, latency, token counts.
- `MAX_ATTEMPTS` is a hardcoded constant. Should be configurable per-request with a graph-level timeout; a slow model makes a 3-attempt run take 2 minutes.
- No persistence — a mid-cycle crash loses the run. LangGraph's checkpointing API (`SqliteSaver` / `PostgresSaver` passed to `compile()`) writes every node transition to disk; resume is one `invoke()` call with the thread ID.
- Generator and evaluator are the same model — self-evaluation is systematically biased toward approving its own style. Production fix: stronger judge model, fine-tuned reward model, or rule-based validator (e.g. execute the code and check the result).

### Open questions / follow-ups
- Alternative technologies not yet covered
