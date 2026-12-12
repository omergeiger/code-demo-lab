#!/usr/bin/env python3
"""
CrewAI hierarchical crew — adapted from demo 09 (sequential).

Only three things change:
  - Tasks have no agent= (manager assigns at runtime)
  - Tasks have no context= (manager handles routing)
  - Process.hierarchical + manager_llm on the Crew
"""

import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv
from crewai import Task, Crew, Process

sys.path.insert(0, str(Path(__file__).parent.parent))
from run import build_agents, DEFAULT_TOPIC, DEFAULT_MODEL

load_dotenv()


def run_crew(topic: str, model: str, verbose: bool) -> str:
    researcher, writer, critic = build_agents(model, verbose)

    # No agent= or context= — the manager decides routing at runtime
    research_task = Task(
        description=(
            "Search Wikipedia for '{topic}' and extract structured notes covering: "
            "core concept (one sentence), key facts (4-5 bullets), how it works "
            "(2-3 sentences), applications (3-4 examples), notable milestones (2-3 events). "
            "Return only the structured notes — no preamble."
        ),
        expected_output=(
            "Structured notes with sections: Core Concept, Key Facts, "
            "How It Works, Applications, Notable Milestones."
        ),
    )

    write_task = Task(
        description=(
            "Using research notes on '{topic}', write a markdown briefing for a technical "
            "professional audience. Include: ## Overview, ## How It Works, ## Key Concepts, "
            "## Applications, ## Historical Context. Be concise but substantive."
        ),
        expected_output=(
            "A complete markdown briefing with five sections: ## Overview, "
            "## How It Works, ## Key Concepts, ## Applications, ## Historical Context."
        ),
    )

    critique_task = Task(
        description=(
            "Review the markdown briefing on '{topic}'. Find 2-4 specific issues. "
            "For each issue state: (1) problem type, (2) the offending sentence quoted exactly, "
            "(3) what would fix it. Return only the numbered list of objections."
        ),
        expected_output=(
            "A numbered list of 2-4 editorial objections, each with: "
            "problem type, the offending sentence quoted, and a suggested fix."
        ),
    )

    print(f"\n{'='*60}")
    print(f"Topic:   {topic}")
    print(f"Model:   {model}")
    print(f"Process: Hierarchical (manager delegates at runtime)")
    print("=" * 60 + "\n")

    crew = Crew(
        agents=[researcher, writer, critic],
        tasks=[research_task, write_task, critique_task],
            process=Process.hierarchical,
        manager_llm=model,
        verbose=verbose,
    )

    result = crew.kickoff(inputs={"topic": topic})
    return result.raw


def main():
    parser = argparse.ArgumentParser(
        description="CrewAI hierarchical crew: manager delegates to Researcher, Writer, Critic"
    )
    parser.add_argument("topic", nargs="?", default=DEFAULT_TOPIC, help="Topic to research")
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help="Provider/model string for workers and manager (e.g. ollama/llama3.2, anthropic/claude-haiku-4-5-20251001)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Show manager delegation decisions and agent internals")
    args = parser.parse_args()

    output = run_crew(args.topic, args.model, args.verbose)

    slug = args.topic.lower().replace(" ", "_")[:40]
    out = f"report_{slug}.md"
    with open(out, "w") as f:
        f.write(f"# {args.topic.title()}\n\n{output}\n")

    print(f"\n{'='*60}")
    print(f"Saved: {out}")
    print("=" * 60)
    print(f"\n{output[:600]}\n...")


if __name__ == "__main__":
    main()
