#!/usr/bin/env python3
"""
CrewAI role-based crew: Researcher → Writer → Critic

Declarative multi-agent pipeline: define what each agent IS (role/goal/backstory)
and what each task REQUIRES, then let CrewAI handle sequencing and context passing.

Compare with demo 05 where the same pipeline is hand-wired with explicit llm() calls.
"""

import argparse
import requests
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process
from crewai.tools import tool

load_dotenv()

DEFAULT_TOPIC = "transformer architecture"
DEFAULT_MODEL = "ollama/qwen2.5:7b"


@tool("Wikipedia Search")
def search_wikipedia(query: str) -> str:
    """Fetch the Wikipedia article summary for the given topic query."""
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(query)}"
    r = requests.get(url, timeout=10, headers={"User-Agent": "crewai-demo/1.0"})
    if r.status_code == 200:
        return r.json().get("extract", "No extract available.")
    return f"No Wikipedia article found for '{query}'."


def build_agents(model: str, verbose: bool) -> tuple[Agent, Agent, Agent]:
    researcher = Agent(
        role="Research Analyst",
        goal="Gather and organize factual information about {topic}",
        backstory=(
            "You are a meticulous research analyst who finds and structures "
            "information from reliable sources. You verify facts before presenting them."
        ),
        tools=[search_wikipedia],
        llm=model,
        verbose=verbose,
    )

    writer = Agent(
        role="Technical Writer",
        goal="Write a clear, structured markdown briefing about {topic}",
        backstory=(
            "You are an experienced technical writer who turns research notes into "
            "clear, well-structured documents for professional audiences."
        ),
        llm=model,
        verbose=verbose,
    )

    critic = Agent(
        role="Editor and Fact-checker",
        goal="Identify specific weaknesses in the draft about {topic}",
        backstory=(
            "You are a rigorous editor who catches vague claims, logical gaps, and "
            "unsupported assertions. You provide actionable, specific feedback."
        ),
        llm=model,
        verbose=verbose,
    )

    return researcher, writer, critic


def run_crew(topic: str, model: str, verbose: bool) -> tuple[str, str]:
    researcher, writer, critic = build_agents(model, verbose)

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
        agent=researcher,
    )

    write_task = Task(
        description=(
            "Using the research notes provided, write a markdown briefing on '{topic}' "
            "for a technical professional audience. Include: ## Overview, ## How It Works, "
            "## Key Concepts, ## Applications, ## Historical Context. "
            "Be concise but substantive — cite specific facts, numbers, or examples."
        ),
        expected_output=(
            "A complete markdown briefing with five sections: ## Overview, "
            "## How It Works, ## Key Concepts, ## Applications, ## Historical Context."
        ),
        agent=writer,
        context=[research_task],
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
        agent=critic,
        context=[write_task],
    )

    print(f"\n{'='*60}")
    print(f"Topic:  {topic}")
    print(f"Model:  {model}")
    print(f"Crew:   Researcher → Writer → Critic")
    print("=" * 60 + "\n")

    crew = Crew(
        agents=[researcher, writer, critic],
        tasks=[research_task, write_task, critique_task],
        process=Process.sequential,
        verbose=verbose,
    )

    result = crew.kickoff(inputs={"topic": topic})

    draft = result.tasks_output[1].raw
    critique = result.tasks_output[2].raw
    return draft, critique


def main():
    parser = argparse.ArgumentParser(
        description="CrewAI crew: Researcher → Writer → Critic"
    )
    parser.add_argument("topic", nargs="?", default=DEFAULT_TOPIC, help="Topic to research")
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help="Provider/model string (e.g. ollama/llama3.2, anthropic/claude-haiku-4-5-20251001)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Show agent internals")
    args = parser.parse_args()

    draft, critique = run_crew(args.topic, args.model, args.verbose)

    print(f"\n  {'─'*50}")
    print("  Critic's objections:")
    print(f"  {'─'*50}")
    for line in critique.strip().split("\n"):
        if line.strip():
            print(f"  {line}")
    print(f"  {'─'*50}\n")

    slug = args.topic.lower().replace(" ", "_")[:40]
    out = f"report_{slug}.md"
    with open(out, "w") as f:
        f.write(f"# {args.topic.title()}\n\n{draft}\n")

    print(f"{'='*60}")
    print(f"Saved: {out}")
    print("=" * 60)
    print(f"\n{draft[:600]}\n...")


if __name__ == "__main__":
    main()
