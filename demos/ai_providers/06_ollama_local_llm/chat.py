#!/usr/bin/env python3
"""
Ollama local LLM chat demo.

Multi-turn CLI chat against a locally-running Ollama model via the REST API.
No SDK needed - just requests against http://localhost:11434.

DEFAULT MODEL: qwen2.5-coder:32b — a code-specialized model (~20 GB at Q4).
It's the default because the primary local-LLM use here is coding / agentic
work (e.g. driving Cline), where a code-specialist beats a larger generalist.
Pass --model llama3.1:70b for broad general chat / world-knowledge instead.
See the README "Which model" section for the full distinction.

IMPORTANT: num_ctx defaults to 4096, not the model's larger built-in default.
On machines with <=64 GB unified memory, a large context window allocates a KV
cache that, combined with the model weights, can exceed available GPU memory and
cause a Metal OOM crash. This is most acute with llama3.1:70b (~42 GB weights);
qwen2.5-coder:32b (~20 GB) leaves far more headroom. 4096 is always safe; with
the 32b you can comfortably scale to 16384+ for real coding context.
"""

import argparse
import json
import sys

import requests

DEFAULT_MODEL = "qwen2.5-coder:32b"
DEFAULT_NUM_CTX = 4096
OLLAMA_BASE = "http://localhost:11434"


def build_parser():
    p = argparse.ArgumentParser(description="Multi-turn chat with a local Ollama model")
    p.add_argument("-m", "--model", default=DEFAULT_MODEL,
                   help=f"Ollama model name (default: {DEFAULT_MODEL})")
    p.add_argument("--num-ctx", type=int, default=DEFAULT_NUM_CTX,
                   help=f"Context window tokens (default: {DEFAULT_NUM_CTX}). "
                        "A model's large built-in default (e.g. 131072 for llama3.1:70b) "
                        "can cause Metal OOM on <=64 GB machines. With qwen2.5-coder:32b "
                        "16384+ is safe; with llama3.1:70b keep this <=8192 unless you have RAM headroom.")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="Print request payload, raw chunk data, and token throughput stats")
    return p


def check_ollama():
    """Return list of locally available model names, or exit if Ollama isn't running."""
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=3)
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]
    except requests.ConnectionError:
        raise SystemExit("Ollama is not running — start it with: ollama serve")


def stream_response(model, messages, num_ctx, verbose):
    """POST to /api/chat with stream=True; print tokens as they arrive."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {"num_ctx": num_ctx},
    }

    if verbose:
        print(f"[verbose] POST {OLLAMA_BASE}/api/chat")
        print(f"[verbose] {len(messages)} message(s), num_ctx={num_ctx}")

    with requests.post(f"{OLLAMA_BASE}/api/chat", json=payload, stream=True) as resp:
        resp.raise_for_status()
        full_text = ""
        stats = {}

        for line in resp.iter_lines():
            if not line:
                continue
            chunk = json.loads(line)

            content = chunk.get("message", {}).get("content", "")
            if content:
                print(content, end="", flush=True)
                full_text += content
                if verbose:
                    print(f"\n[verbose] chunk: {repr(content)}", end="", flush=True)

            if chunk.get("done"):
                stats = chunk

        print()

        if verbose and stats:
            ec = stats.get("eval_count", 0)
            ed = stats.get("eval_duration", 1) or 1
            tps = ec / (ed / 1e9)
            load_s = stats.get("load_duration", 0) / 1e9
            total_s = stats.get("total_duration", 0) / 1e9
            print(f"[verbose] generated {ec} tokens at {tps:.1f} tok/s  "
                  f"(load: {load_s:.2f}s, total: {total_s:.2f}s)")

    return full_text


def main():
    args = build_parser().parse_args()
    available = check_ollama()

    if args.model not in available:
        print(f"Model '{args.model}' not found locally.")
        print(f"Available: {', '.join(available) or 'none'}")
        print(f"Pull it with: ollama pull {args.model}")
        sys.exit(1)

    print(f"Ollama chat  (model: {args.model}, num_ctx: {args.num_ctx})  — type 'quit' to exit\n")
    history = []

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input or user_input.lower() in {"quit", "exit"}:
            break

        history.append({"role": "user", "content": user_input})

        model_label = args.model.split(":")[0].capitalize()
        print(f"{model_label}: ", end="", flush=True)

        reply = stream_response(args.model, history, args.num_ctx, args.verbose)
        history.append({"role": "assistant", "content": reply})
        print()


if __name__ == "__main__":
    main()
