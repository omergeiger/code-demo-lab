#!/usr/bin/env python3
"""
Gemini API streaming chat demo.

Multi-turn CLI conversation with gemini-2.0-flash-lite (free tier).
Tokens stream to stdout as they arrive.
"""

import argparse
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from google import genai

DEFAULT_MODEL = "gemini-2.5-flash-lite"  # free-tier default; see README for other options


def build_parser():
    p = argparse.ArgumentParser(description="Streaming chat with Gemini Flash")
    p.add_argument("-m", "--model", default=DEFAULT_MODEL,
                   help=f"Model to use (default: {DEFAULT_MODEL})")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="Print token chunks and usage metadata")
    return p


def main():
    args = build_parser().parse_args()
    model = args.model

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY not set — add it to a .env file or export it")

    client = genai.Client(api_key=api_key)
    history = []

    print(f"Gemini Flash chat  (model: {model})  — type 'quit' to exit\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input or user_input.lower() in {"quit", "exit"}:
            break

        history.append({"role": "user", "parts": [{"text": user_input}]})

        if args.verbose:
            print(f"[verbose] sending {len(history)} turn(s) to {model}")

        print("Gemini: ", end="", flush=True)
        response_text = ""

        for chunk in client.models.generate_content_stream(
            model=model,
            contents=history,
        ):
            if chunk.text:
                print(chunk.text, end="", flush=True)
                response_text += chunk.text
                if args.verbose:
                    print(f"\n[verbose] chunk: {repr(chunk.text)}", end="", flush=True)

        print()  # newline after streamed response

        if args.verbose and hasattr(chunk, "usage_metadata") and chunk.usage_metadata:
            m = chunk.usage_metadata
            print(f"[verbose] tokens — prompt: {m.prompt_token_count}, "
                  f"candidates: {m.candidates_token_count}, "
                  f"total: {m.total_token_count}")

        history.append({"role": "model", "parts": [{"text": response_text}]})
        print()


if __name__ == "__main__":
    main()
