#!/usr/bin/env python3
"""
Pydantic AI typed agent: extract a structured startup profile from unstructured text.
The agent returns a validated StartupProfile Pydantic model instead of raw text.
"""

import argparse
import json
from typing import Optional
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from dotenv import load_dotenv

load_dotenv()

# --- Output models ----------------------------------------------------------------

class FundingRound(BaseModel):
    round_type: Optional[str] = Field(None, description="Seed, Series A, Series B, etc.")
    amount_usd_millions: Optional[float] = None
    lead_investor: Optional[str] = None


class StartupProfile(BaseModel):
    name: str
    founded_year: Optional[int] = None
    industry: str
    one_line_description: str
    products: list[str] = Field(default_factory=list, description="Key products or models")
    latest_funding: Optional[FundingRound] = None
    key_investors: list[str] = Field(default_factory=list)
    employee_count_estimate: Optional[str] = Field(None, description="e.g. '50-200', '1000+'")
    headquartered_in: Optional[str] = None


# --- Default input ----------------------------------------------------------------

DEFAULT_TEXT = """
Mistral AI, founded in 2023 by former DeepMind and Meta researchers Arthur Mensch,
Guillaume Lample, and Timothée Lacroix, is a Paris-based AI startup focused on
building efficient open-weight language models. The company raised a €385 million
Series A in June 2023 led by Andreessen Horowitz, followed by a €600 million
Series B in June 2024 at a €6 billion valuation. Mistral's flagship products include
Mistral 7B, Mixtral 8x7B (a mixture-of-experts model), and their commercial
Mistral Large model. The company competes directly with OpenAI and Anthropic while
maintaining a strong commitment to open weights. Mistral currently employs around
200 people.
"""


# --- Agent & run ------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Extract a structured startup profile from text")
    parser.add_argument("text", nargs="?", help="Article text to analyze (default: built-in Mistral sample)")
    parser.add_argument("--model", default="claude-haiku-4-5-20251001", help="Anthropic model ID")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print schema, usage, raw result")
    args = parser.parse_args()

    text = args.text or DEFAULT_TEXT.strip()

    agent = Agent(
        f"anthropic:{args.model}",
        output_type=StartupProfile,
        system_prompt=(
            "You are a precise startup analyst. Extract a structured profile from the "
            "provided text. Use null for any field not mentioned in the text."
        ),
    )

    if args.verbose:
        print(f"[verbose] model  : {args.model}")
        print(f"[verbose] schema : {json.dumps(StartupProfile.model_json_schema(), indent=2)}")
        print(f"[verbose] input  : {len(text)} chars\n")

    result = agent.run_sync(text)
    profile: StartupProfile = result.output

    if args.verbose:
        print(f"[verbose] usage  : {result.usage}")
        print(f"[verbose] output : {profile.model_dump_json(indent=2)}\n")

    print("=== Startup Profile ===")
    print(f"Company     : {profile.name}")
    print(f"Industry    : {profile.industry}")
    print(f"Founded     : {profile.founded_year or 'unknown'}")
    print(f"HQ          : {profile.headquartered_in or 'unknown'}")
    print(f"Employees   : {profile.employee_count_estimate or 'unknown'}")
    print(f"Description : {profile.one_line_description}")

    if profile.products:
        print(f"Products    : {', '.join(profile.products)}")

    if profile.latest_funding:
        f = profile.latest_funding
        parts = [f.round_type, f"${f.amount_usd_millions}M" if f.amount_usd_millions else None,
                 f"led by {f.lead_investor}" if f.lead_investor else None]
        print(f"Funding     : {' — '.join(p for p in parts if p)}")

    if profile.key_investors:
        print(f"Investors   : {', '.join(profile.key_investors)}")


if __name__ == "__main__":
    main()
