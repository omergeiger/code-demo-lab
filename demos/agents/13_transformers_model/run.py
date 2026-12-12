#!/usr/bin/env python3
"""
In-process HuggingFace Transformers inference demo.

Shows what inference actually is at the library level:
  1. Load weights from HuggingFace Hub into this process
  2. Tokenize the prompt using the model's vocabulary
  3. Run autoregressive generation: forward pass → sample next token → repeat
  4. Decode the output token IDs back to text

No HTTP server, no API key, no agent framework. This is the foundation that
Ollama, vLLM, LM Studio, and smolagents TransformersModel all build on top of.

Swap any HuggingFace instruct model with --model without touching the code.
"""

import argparse
import os
import time

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

DEFAULT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
DEFAULT_PROMPT = (
    "Explain what happens during a transformer forward pass, in 2-3 sentences."
)


def load_model(model_id: str, verbose: bool):
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        device_map=os.environ.get("DEVICE") or "auto",
        torch_dtype="auto",
    )
    model.eval()

    if verbose:
        device = next(model.parameters()).device
        dtype = next(model.parameters()).dtype
        total_params = sum(p.numel() for p in model.parameters())
        cfg = model.config
        print(f"[model] {model_id}")
        print(f"        device={device}  dtype={dtype}  params={total_params / 1e6:.0f}M")
        print(f"        layers={cfg.num_hidden_layers}  heads={cfg.num_attention_heads}"
              f"  vocab={cfg.vocab_size}")

    return tokenizer, model


def build_prompt(tokenizer, user_text: str, verbose: bool) -> str:
    messages = [
        {"role": "system", "content": "You are a helpful, concise assistant."},
        {"role": "user", "content": user_text},
    ]
    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    if verbose:
        print(f"\n[chat template] rendered prompt ({len(prompt)} chars):")
        print("  " + repr(prompt[:200]) + ("..." if len(prompt) > 200 else ""))
    return prompt


def generate(
    tokenizer,
    model,
    prompt: str,
    max_new_tokens: int,
    temperature: float,
    verbose: bool,
) -> str:
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    n_prompt_tokens = inputs["input_ids"].shape[1]

    if verbose:
        print(f"\n[tokenizer] prompt → {n_prompt_tokens} input tokens")
        first_10 = [tokenizer.decode([t]) for t in inputs["input_ids"][0][:10].tolist()]
        print(f"[tokenizer] first 10 tokens: {first_10}")

    print(f"\nGenerating (max_new_tokens={max_new_tokens}, temperature={temperature})...\n")

    t0 = time.perf_counter()
    with torch.inference_mode():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            temperature=temperature if temperature > 0 else 1.0,
            do_sample=temperature > 0,
        )
    elapsed = time.perf_counter() - t0

    # Decode only the newly generated tokens (exclude the prompt prefix)
    new_ids = output_ids[0][n_prompt_tokens:]
    response = tokenizer.decode(new_ids, skip_special_tokens=True)

    if verbose:
        n_new = new_ids.shape[0]
        print(f"[generate] {n_new} new tokens in {elapsed:.1f}s  ({n_new / elapsed:.1f} tok/s)")

    return response


def main():
    parser = argparse.ArgumentParser(
        description="In-process HuggingFace inference: load weights, tokenize, generate, decode"
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        metavar="MODEL_ID",
        help=f"HuggingFace model ID (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--prompt",
        default=DEFAULT_PROMPT,
        metavar="TEXT",
        help="User prompt to send to the model",
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=256,
        metavar="N",
        help="Maximum tokens to generate (default: 256)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        metavar="T",
        help="Sampling temperature: 0=greedy, >0=stochastic (default: 0)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show model internals: device/dtype/params, chat template, token IDs, tok/s",
    )
    args = parser.parse_args()

    print(f"Loading {args.model} (first run downloads weights to ~/.cache/huggingface/)...")
    tokenizer, model = load_model(args.model, verbose=args.verbose)

    prompt = build_prompt(tokenizer, args.prompt, verbose=args.verbose)

    if args.verbose:
        print(f"\n[prompt] {args.prompt}")

    response = generate(
        tokenizer,
        model,
        prompt,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        verbose=args.verbose,
    )

    print("=" * 60)
    print("RESPONSE:")
    print(response)
    print("=" * 60)


if __name__ == "__main__":
    main()
