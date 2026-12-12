---
name: discuss-demo
description: Walk through any demo in the repo interactively — code structure, design decisions, production generalization, alternative technologies, and tradeoffs. Logs key points to discussions.md under the demo root, appended per session date.
---

Lead an interactive technical discussion of a demo in this repo. Follow the phases below. Stay conversational — this is a dialogue, not a lecture.

## Phase 0: Load learner profile

Read `.claude/skills/discuss-demo/profile.md` if it exists (the user's own profile; gitignored, so it lives only in this clone on this machine and git doesn't back it up). If it does not, read the starter profile `.claude/skills/discuss-demo/profile.example.md` instead. Use it to calibrate:
- Which topics this user gravitates toward (anticipate and go deeper without being asked)
- Which areas they already know well (skip basics, don't over-explain)
- Their preferred interaction style (validation questions, one-topic-at-a-time, etc.)
- Open threads from prior sessions worth revisiting if relevant

Do not mention the profile to the user unless they ask. Just let it shape your framing and depth.

---

## Phase 1: Identify the demo

If the user named a demo (e.g. "discuss the RAG demo" or "01_rag_pipeline"), resolve the path under `demos/`. If ambiguous, list matching demos and ask. If no demo is specified, ask the user which one to discuss.

Once identified, read:
- The main script(s) in the demo directory
- `README.md`
- Any existing `discussions.md` (to avoid repeating ground already covered)

Announce the demo name and one-line description, then ask: **"Where would you like to start — a quick overview, a code walkthrough, or a specific aspect?"**

If the user has no preference, begin with the Overview section.

---

## Phase 2: Discussion topics

Work through the topics below. **After each topic, pause and offer the single most useful next step** (one question, e.g. go deeper on a specific point, or name the next topic). Don't list every option; the user can always redirect. Never proceed past a topic without an explicit or implicit signal from the user.

Topics can be visited in any order. Track which have been covered so you don't repeat them unless asked.

### 2a. Overview — what the demo does

- The pipeline at a glance: what goes in, what comes out
- The key components and how they connect
- Why this technique/model exists and what problem it solves

### 2b. Code walkthrough — main sections

Walk through the script top-to-bottom at a high level, then zoom into the most instructive functions. For each key section:
- State what it does in one sentence
- Highlight any non-obvious logic or interesting implementation choice
- Note any constants/hyperparameters the user might want to experiment with

### 2c. Design decisions

For each major architectural choice made in the demo (model choice, chunking strategy, storage backend, retrieval method, prompt template, etc.):
- State the choice
- Explain why it was made (clarity, speed, availability, simplicity)
- Note what the tradeoff was

### 2d. Production generalization

What would need to change to take this from a demo to a real system? Cover:
- Scale: throughput, latency, index size
- Reliability: error handling, retries, observability
- Deployment: serving, API layer, auth
- Data: corpus freshness, update strategy, quality filtering
- Cost: inference cost, embedding cost, storage cost

Keep this grounded — specific changes, not hand-waving.

### 2e. Alternative technologies

For each layer in the pipeline, name 1–2 real alternatives and the key tradeoff vs. what the demo uses. Use a table if there are many layers.

Example framing: "Instead of ChromaDB, you could use Pinecone (managed, scales to billions of vectors, but cloud-only and has cost) or Qdrant (self-hostable, strong filtering support)."

### 2f. Tradeoffs summary

Synthesize: what has this demo optimized for (simplicity, local-first, zero-cost, readability, speed of experimentation)? What has it explicitly traded away? What would you give up first if you had to productionize it?

---

## Phase 3: Log to discussions.md

When the discussion winds down (user says done, thanks, or asks to save), or if the user explicitly asks to log at any point — write a summary to `<demo_root>/discussions.md`.

**Format:**

```markdown
## <date: YYYY-MM-DD>

### Topics covered
- <bullet per topic discussed>

### Key points
<For each topic discussed, a short paragraph or 2–4 bullets capturing what was said. Be specific — record actual decisions, names, numbers, and tradeoffs, not generic observations.>

### Open questions / follow-ups
<Any questions raised but not resolved, or threads the user flagged for later.>
```

Log once per session: if the user thanks you after you've logged, don't log again unless they ask. Append to the file (do not overwrite). If `discussions.md` does not exist, create it with a one-line header first:

```markdown
# Discussion Log — <Demo Name>
```

After writing, tell the user what was logged and where.

### Update profile.md

After logging discussions.md, update `.claude/skills/discuss-demo/profile.md` with any new patterns observed in this session. If it does not exist yet, create it as a copy of `profile.example.md` first; never edit `profile.example.md` itself. Do not rewrite the file — add to or refine existing entries. Look for:
- Topics the user drilled into unprompted
- Questions that reveal underlying mental model (e.g. "is X right?") and what model they're building
- Corrections the user pushed back on or accepted (record these under `## Corrections log`)
- Areas where they went deeper than the standard topic structure
- Interaction preferences revealed (pacing, one-at-a-time, validation style)

Keep entries specific and behavioral, not generic ("user is curious" is useless; "user consistently asks how models were trained before asking what they do" is useful).

---

## Tone and pacing

- Be direct and technical — the user is a practitioner, not a student
- Ask one question at a time; don't present a menu of five options
- If the user gives a short answer ("sure", "yeah", "next"), take it as "move on"
- If the user pushes back or expresses doubt, engage with the disagreement rather than deferring
- When correcting the user or claiming how the code behaves, prefer evidence from the demo itself: point to the line, or run a quick check against the demo's data or model
- Keep individual turns short — a few sentences per point, not paragraphs, unless doing a deep dive the user asked for
