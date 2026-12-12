# Discussion Log — Pydantic AI Typed Agent

## 2026-06-01

### Topics covered
- Under-the-hood mechanics: how structured output is enforced
- What forces the LLM to call the synthetic tool
- How the LLM knows what schema to produce
- Failure and retry loop
- Nested model handling in JSON Schema
- Comparison with the trivial `json.loads` approach

### Key points

**Enforcement mechanism**
pydantic-ai registers a synthetic tool called `final_result` whose argument schema is the JSON Schema derived from the output model. It then sets `tool_choice: {type: "tool", name: "final_result"}` on the API call — a hard API-level constraint that makes free-text responses structurally impossible. The LLM has no discretion; it cannot not call the tool. This is Anthropic-specific; OpenAI may use `response_format: {type: "json_schema"}` (constrained decoding) instead.

**The schema as the real prompt**
The Pydantic model definition IS the instruction to the LLM. Field names, `Optional[...]` (→ `anyOf: [type, null]`), `required` array, and `Field(description="...")` strings all get serialized into the tool's argument schema and read by the LLM exactly like prompt text. The `system_prompt` on the agent is secondary. Practical implication: field naming quality directly affects extraction accuracy.

**Failure and retry**
On Pydantic validation failure, pydantic-ai sends the error details back to the LLM as a follow-up message and asks it to call `final_result` again with corrected arguments. This loop runs up to `retries` times (default: 1, so 2 total attempts). Exhausting retries raises `UnexpectedModelBehavior`.

**Nested models**
Nested Pydantic models (e.g. `FundingRound` inside `StartupProfile`) are emitted as `$defs` with `$ref` pointers in the JSON Schema. The LLM receives the full nested structure and must produce a nested JSON object when calling the tool. `Optional[FundingRound]` generates `anyOf: [$ref, null]`, giving the LLM a clear binary: full nested object or null.

**vs. `json.loads`**
The trivial approach (prompt says "return JSON", call `json.loads`) fails on: non-JSON responses (prose, markdown fences), missing/wrong-type fields (no schema enforcement), no retry, and produces an untyped `dict`. pydantic-ai closes all four gaps: machine-readable schema via tool definition, protocol-level forcing, built-in retry with error feedback, and a fully typed Python object out.

### Open questions / follow-ups
- How does pydantic-ai handle streaming with structured output? (validation can only happen once the full tool call is received)
- Worth exploring: `deps_type` and `RunContext` for dependency injection into tool functions
