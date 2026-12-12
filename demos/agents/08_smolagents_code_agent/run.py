#!/usr/bin/env python3
"""
smolagents CodeAgent: data analysis via code-as-actions.

Instead of calling predefined tool schemas (see demo 03), the agent writes
and executes Python at each step — pandas, matplotlib, stdlib — whatever
it needs. The interpreter output feeds back as an observation and the agent
iterates until the task is complete.

Paradigm contrast
-----------------
Function-calling (demo 03): LLM picks a pre-registered tool and passes typed
  args, e.g. get_top_products(n=3). You must anticipate every operation.

smolagents CodeAgent: LLM writes arbitrary Python, executes it in a local
  interpreter (import allowlist, not a sandbox), reads stdout, and loops. No pre-registration needed — the
  full expressiveness of Python is the tool.
"""

import argparse
import csv
import os
import random
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Synthetic dataset
# ---------------------------------------------------------------------------

PRODUCTS = ["Widget A", "Widget B", "Gadget X", "Gadget Y", "Doohickey", "Thingamajig"]
UNIT_PRICES = {
    "Widget A": 29.99,
    "Widget B": 49.99,
    "Gadget X": 99.99,
    "Gadget Y": 149.99,
    "Doohickey": 9.99,
    "Thingamajig": 24.99,
}
# Give Gadget X and Gadget Y a clear top-revenue advantage for interesting results
MONTHLY_UNITS_RANGE = {
    "Widget A": (100, 300),
    "Widget B": (80, 200),
    "Gadget X": (150, 450),
    "Gadget Y": (200, 500),
    "Doohickey": (300, 600),
    "Thingamajig": (50, 150),
}


def generate_sales_csv(path: Path) -> None:
    random.seed(42)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "product", "units_sold", "unit_price", "revenue"])
        writer.writeheader()
        for month in range(1, 13):
            d = date(2023, month, 1)
            for product in PRODUCTS:
                lo, hi = MONTHLY_UNITS_RANGE[product]
                units = random.randint(lo, hi)
                price = UNIT_PRICES[product]
                writer.writerow({
                    "date": d.strftime("%Y-%m-%d"),
                    "product": product,
                    "units_sold": units,
                    "unit_price": price,
                    "revenue": round(units * price, 2),
                })


# ---------------------------------------------------------------------------
# Model selection: local Ollama (default) or HF Inference API (--backend hf)
# ---------------------------------------------------------------------------

OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_MODEL = "qwen2.5:7b"


def build_model(backend: str, verbose: bool):
    if backend == "hf":
        hf_token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN")
        if not hf_token:
            raise SystemExit("--backend hf needs HF_TOKEN in .env or the environment.")
        from smolagents import InferenceClientModel
        model_id = "Qwen/Qwen2.5-Coder-32B-Instruct"
        if verbose:
            print(f"[model] HuggingFace Inference API — {model_id}")
        return InferenceClientModel(model_id, token=hf_token)

    # Local Ollama via its OpenAI-compatible endpoint (no litellm needed)
    from smolagents import OpenAIServerModel
    if verbose:
        print(f"[model] Ollama: {OLLAMA_MODEL} at {OLLAMA_BASE_URL}")
    print(f"NOTE: Using Ollama ({OLLAMA_MODEL}). Make sure Ollama is running locally.")
    return OpenAIServerModel(
        model_id=OLLAMA_MODEL,
        api_base=OLLAMA_BASE_URL,
        api_key="ollama",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="smolagents CodeAgent: analyze sales data by writing and executing Python"
    )
    parser.add_argument("--csv", metavar="PATH", help="Sales CSV path (auto-generated if omitted)")
    parser.add_argument(
        "--output-chart", metavar="PATH", default="top_products.png",
        help="Bar chart output path (default: top_products.png)"
    )
    parser.add_argument(
        "--backend", choices=["ollama", "hf"], default="ollama",
        help="ollama = local model (default); hf = Hugging Face Inference API (needs HF_TOKEN, sends the data to HF)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Show model selection, full task, and pipeline internals (verbosity_level=2)"
    )
    args = parser.parse_args()

    # Resolve / generate CSV
    csv_path = Path(args.csv).resolve() if args.csv else (Path(__file__).parent / "sales_data.csv").resolve()
    if not csv_path.exists():
        print(f"Generating synthetic sales data -> {csv_path.name}")
        generate_sales_csv(csv_path)
    else:
        print(f"Using CSV: {csv_path}")

    chart_path = (Path(__file__).parent / args.output_chart).resolve()

    # Build model and agent
    model = build_model(args.backend, verbose=args.verbose)

    from smolagents import CodeAgent

    agent = CodeAgent(
        tools=[],
        model=model,
        additional_authorized_imports=["pandas", "matplotlib", "matplotlib.pyplot", "matplotlib.figure"],
        verbosity_level=2 if args.verbose else 1,
    )

    task = (
        f"You have a sales dataset at '{csv_path}' with columns: "
        "date (YYYY-MM-DD, always the 1st of each month), product, units_sold, unit_price, revenue.\n\n"
        "Important: use a non-interactive matplotlib backend. At the top of any code that uses "
        "matplotlib, add `import matplotlib; matplotlib.use('Agg')` before other matplotlib imports.\n\n"
        "Perform the following analysis:\n"
        "1. Find the top 3 products by total revenue across all months. Print a ranked table.\n"
        "2. Compute month-over-month revenue growth (%) for the entire dataset "
        "(sum all products per month). Print each month label and its growth % "
        "(first month has no prior, skip it).\n"
        f"3. Save a horizontal bar chart of the top 3 products by total revenue to '{chart_path}'.\n\n"
        "When all steps are done, call final_answer() with a brief plain-English summary "
        "of the key findings (top products, revenue range, notable growth months)."
    )

    if args.verbose:
        print("\n" + "=" * 60)
        print("TASK SENT TO AGENT:")
        print(task)
        print("=" * 60 + "\n")

    print("Running CodeAgent — watch each code step below:\n")
    result = agent.run(task)

    print("\n" + "=" * 60)
    print("FINAL ANSWER:")
    print(result)
    print("=" * 60)

    if chart_path.exists():
        print(f"\nChart saved -> {chart_path.name}")


if __name__ == "__main__":
    main()
