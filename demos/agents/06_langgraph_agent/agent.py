"""
LangGraph self-correcting answer agent.

Graph topology:
    [generate] → [evaluate] → conditional edge
                                  "revise" → [generate]   (cycle)
                                  "done"   → END
"""

import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from langgraph.graph import END, StateGraph

RUNS_DIR = Path(__file__).parent / "runs"

MAX_ATTEMPTS = 3
DEFAULT_MODEL = "llama3.2"
DEFAULT_QUESTION = "Explain why transformers replaced RNNs for sequence modeling."


class AgentState(TypedDict):
    question: str
    answer: str
    feedback: str
    attempts: int


def make_generate_node(llm: ChatOllama, verbose: bool):
    def generate(state: AgentState) -> AgentState:
        feedback = state.get("feedback", "")
        user_content = state["question"]
        if feedback:
            user_content += (
                f"\n\nYour previous answer was insufficient."
                f"\nFeedback: {feedback}"
                f"\nPlease write an improved answer."
            )

        if verbose:
            print(f"\n[generate] attempt {state['attempts'] + 1}")
            print(f"[generate] prompt snippet: {user_content[:200]}")

        messages = [
            SystemMessage(content="You are a helpful assistant. Answer clearly and completely."),
            HumanMessage(content=user_content),
        ]
        response = llm.invoke(messages)
        answer = response.content.strip()

        if verbose:
            print(f"[generate] answer ({len(answer)} chars): {answer[:300]}")

        return {**state, "answer": answer, "attempts": state["attempts"] + 1}

    return generate


def make_evaluate_node(llm: ChatOllama, verbose: bool):
    def evaluate(state: AgentState) -> AgentState:
        prompt = (
            f"Evaluate the answer below.\n\n"
            f"Question: {state['question']}\n\n"
            f"Answer: {state['answer']}\n\n"
            "Is this answer complete, accurate, and sufficiently detailed?\n"
            "- If YES: respond with exactly the word DONE\n"
            "- If NO:  respond with REVISE: <one sentence on what is missing or wrong>\n\n"
            "Your response:"
        )

        if verbose:
            print(f"\n[evaluate] judging answer...")

        verdict = llm.invoke([HumanMessage(content=prompt)]).content.strip()

        if verbose:
            print(f"[evaluate] verdict: {verdict}")

        if verdict.upper().startswith("DONE"):
            return {**state, "feedback": ""}

        feedback = verdict.replace("REVISE:", "").strip() if "REVISE:" in verdict else verdict
        return {**state, "feedback": feedback}

    return evaluate


def route(state: AgentState) -> str:
    """Route back to generate for revision, or exit when satisfied / max attempts hit."""
    if not state["feedback"] or state["attempts"] >= MAX_ATTEMPTS:
        return "done"
    return "revise"


def build_graph(model: str, verbose: bool):
    llm = ChatOllama(model=model, temperature=0.3)

    graph = StateGraph(AgentState)
    graph.add_node("generate", make_generate_node(llm, verbose))
    graph.add_node("evaluate", make_evaluate_node(llm, verbose))

    graph.set_entry_point("generate")
    graph.add_edge("generate", "evaluate")
    graph.add_conditional_edges(
        "evaluate",
        route,
        {"revise": "generate", "done": END},
    )

    return graph.compile()


def save_run(question: str, model: str, rounds: list[dict], final_answer: str) -> Path:
    RUNS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    slug = re.sub(r"[^a-z0-9]+", "-", question.lower())[:40].strip("-")
    path = RUNS_DIR / f"{timestamp}_{slug}.md"

    lines = [
        f"# Run: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Question:** {question}",
        f"**Model:** {model}",
        "",
    ]
    for r in rounds:
        lines += [
            f"## Attempt {r['attempt']}",
            "",
            r["answer"],
            "",
            f"**Feedback:** {r['feedback']}",
            "",
        ]
    lines += ["## Final Answer", "", final_answer, ""]

    path.write_text("\n".join(lines))
    return path


def main():
    parser = argparse.ArgumentParser(description="LangGraph self-correcting answer agent")
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION, help="Question to answer")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model name")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show graph internals")
    args = parser.parse_args()

    print(f"Model    : {args.model}")
    print(f"Question : {args.question}\n")

    app = build_graph(args.model, args.verbose)

    initial: AgentState = {
        "question": args.question,
        "answer": "",
        "feedback": "",
        "attempts": 0,
    }

    rounds = []
    current_answer = None
    final = None

    for step in app.stream(initial):
        if "generate" in step:
            current_answer = step["generate"]["answer"]
            final = step["generate"]
        elif "evaluate" in step:
            state = step["evaluate"]
            rounds.append({
                "attempt": state["attempts"],
                "answer": current_answer,
                "feedback": state["feedback"] or "DONE",
            })
            final = state

    print(f"\n--- Final Answer (after {final['attempts']} attempt(s)) ---\n")
    print(final["answer"])

    run_path = save_run(args.question, args.model, rounds, final["answer"])
    print(f"\nRun saved → {run_path}")


if __name__ == "__main__":
    main()
