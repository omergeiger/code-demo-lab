#!/usr/bin/env python3
"""
Multi-agent pipeline: Researcher → Writer → Critic → Writer (revision)

Shows how specialized agents with distinct roles produce better output than a
single agent doing everything — a Critic cannot objectively review its own work
the way a separate agent can.
"""

import argparse
import requests
from ollama import chat

DEFAULT_MODEL = "qwen2.5:7b"
DEFAULT_TOPIC = "transformer architecture"

# ── Wikipedia tool ─────────────────────────────────────────────────────────────

def search_wikipedia(query: str) -> str:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(query)}"
    r = requests.get(url, timeout=10, headers={"User-Agent": "multi-agent-demo/1.0"})
    if r.status_code == 200:
        return r.json().get("extract", "No extract available.")
    return f"No Wikipedia article found for '{query}'."


# ── LLM call ───────────────────────────────────────────────────────────────────

def llm(system: str, user: str, model: str) -> str:
    response = chat(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response.message.content.strip()


# ── Agent system prompts ───────────────────────────────────────────────────────

RESEARCHER_SYSTEM = """\
You are a research analyst. Given a topic and Wikipedia source text, extract and
organize the key information into structured notes.

Format your output as:
**Core Concept**: one-sentence definition
**Key Facts**: 4-5 bullet points (important dates, numbers, people)
**How It Works**: 2-3 sentences on mechanism or process
**Applications**: 3-4 real-world uses
**Notable Milestones**: 2-3 key historical moments

Return only the structured notes. No preamble or conclusion.
"""

WRITER_SYSTEM = """\
You are a technical writer. Given research notes on a topic, write a clear
markdown briefing for a technical professional audience.

Structure the report with:
## Overview
## How It Works
## Key Concepts
## Applications
## Historical Context

Be concise but substantive. Cite specific facts, numbers, or examples from the
notes. Avoid vague generalities.
"""

CRITIC_SYSTEM = """\
You are a rigorous editor and fact-checker reviewing a technical briefing.
Your job is to find specific weaknesses — not to praise.

For each issue you find, state:
1. The problem type (vague claim / missing context / unsupported assertion / logical gap)
2. The offending sentence (quote it exactly)
3. What would fix it

Find 2-4 genuine issues. Return only the list of objections.
"""

REVISER_SYSTEM = """\
You are a technical writer revising a briefing document. You will receive the
original draft and a list of specific editorial objections.

Address each objection in your revision. Keep what works; improve what doesn't.
Return the complete revised markdown report — not a diff, not a commentary.
"""


# ── Pipeline ───────────────────────────────────────────────────────────────────

def run_pipeline(topic: str, model: str, verbose: bool) -> str:
    def vprint(*args, **kwargs):
        if verbose:
            print(*args, **kwargs)

    print(f"\n{'='*60}")
    print(f"Topic:    {topic}")
    print(f"Model:    {model}")
    print(f"Pipeline: Researcher → Writer → Critic → Revision")
    print("=" * 60)

    # ── 1. Researcher ──────────────────────────────────────────────────────────
    print("\n[1/4] Researcher — fetching Wikipedia...")
    raw = search_wikipedia(topic)
    vprint(f"\n  Wikipedia source ({len(raw)} chars):\n  {raw[:500]}...\n")

    notes = llm(
        RESEARCHER_SYSTEM,
        f"Topic: {topic}\n\nSource:\n{raw}",
        model,
    )
    vprint(f"  Structured notes:\n{notes}\n")
    print("  ✓ Research notes ready")

    # ── 2. Writer (first draft) ────────────────────────────────────────────────
    print("\n[2/4] Writer — drafting briefing...")
    draft = llm(
        WRITER_SYSTEM,
        f"Topic: {topic}\n\nResearch notes:\n{notes}",
        model,
    )
    vprint(f"\n  First draft:\n{draft}\n")
    print("  ✓ First draft ready")

    # ── 3. Critic ─────────────────────────────────────────────────────────────
    print("\n[3/4] Critic — reviewing draft...")
    critique = llm(
        CRITIC_SYSTEM,
        f"Review this briefing on '{topic}':\n\n{draft}",
        model,
    )

    # Always show the critique — it's the key teaching output
    print(f"\n  {'─'*50}")
    print(f"  Critic's objections:")
    print(f"  {'─'*50}")
    for line in critique.strip().split("\n"):
        if line.strip():
            print(f"  {line}")
    print(f"  {'─'*50}\n")

    # ── 4. Writer (revision) ───────────────────────────────────────────────────
    print("[4/4] Writer — revising based on critique...")
    final = llm(
        REVISER_SYSTEM,
        f"Original draft:\n{draft}\n\nCritique to address:\n{critique}",
        model,
    )
    vprint(f"\n  Revised report:\n{final}\n")
    print("  ✓ Revision complete")

    return final


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Multi-agent research pipeline: Researcher → Writer → Critic → Revision"
    )
    parser.add_argument("topic", nargs="?", default=DEFAULT_TOPIC, help="Topic to research")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model name")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show agent internals")
    args = parser.parse_args()

    final = run_pipeline(args.topic, args.model, args.verbose)

    slug = args.topic.lower().replace(" ", "_")[:40]
    out = f"report_{slug}.md"
    with open(out, "w") as f:
        f.write(f"# {args.topic.title()}\n\n{final}\n")

    print(f"\n{'='*60}")
    print(f"Saved: {out}")
    print("=" * 60)
    print(f"\n{final[:600]}\n...")
