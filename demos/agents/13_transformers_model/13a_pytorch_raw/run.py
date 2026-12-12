#!/usr/bin/env python3
"""
Pure PyTorch inference demo (13a — pivot of 13).

Replaces every HuggingFace transformers call with its raw PyTorch equivalent:

  demo 13 (transformers)           →  demo 13a (raw PyTorch)
  ──────────────────────────────────────────────────────────────
  AutoModelForCausalLM             →  hand-coded nn.Module stack
  model.generate()                 →  explicit Python for-loop
  AutoTokenizer                    →  tokenizers.Tokenizer directly
  apply_chat_template()            →  hardcoded ChatML f-string
  device_map="auto" (accelerate)   →  torch.backends.mps.is_available()

Weights load from the same HF Hub cache as demo 13 — no re-download.
The module hierarchy is named to match HF exactly so load_state_dict works.

Note: no KV cache → each generation step re-runs the full forward pass over
all tokens. Correct output, lower throughput than demo 13.
"""

import argparse
import json
import os
import time

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch
import torch.nn as nn
import torch.nn.functional as F
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from tokenizers import Tokenizer

DEFAULT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
DEFAULT_PROMPT = (
    "Explain what happens during a transformer forward pass, in 2-3 sentences."
)
SYSTEM_PROMPT = "You are a helpful, concise assistant."

# ---------------------------------------------------------------------------
# Architecture
# Named to mirror HuggingFace Qwen2ForCausalLM so load_state_dict works directly.
# ---------------------------------------------------------------------------


class RMSNorm(nn.Module):
    """Root-mean-square layer norm (no mean subtraction, no bias)."""

    def __init__(self, dim: int, eps: float):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        dtype = x.dtype
        x = x.float()  # upcast for numerical stability (matches HF)
        x = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)
        return (self.weight * x).to(dtype)


def _precompute_rope(head_dim: int, max_seq: int, theta: float):
    """Precompute RoPE cos/sin table. Equivalent to HF Qwen2RotaryEmbedding."""
    inv_freq = 1.0 / (theta ** (torch.arange(0, head_dim, 2).float() / head_dim))
    t = torch.arange(max_seq).float()
    freqs = torch.outer(t, inv_freq)        # [max_seq, head_dim//2]
    emb = torch.cat([freqs, freqs], dim=-1) # [max_seq, head_dim]
    return emb.cos(), emb.sin()


def _apply_rope(q: torch.Tensor, k: torch.Tensor,
                cos: torch.Tensor, sin: torch.Tensor):
    """Apply rotary position embeddings. cos/sin are [T, head_dim]."""
    cos = cos.unsqueeze(0).unsqueeze(0)  # [1, 1, T, head_dim]
    sin = sin.unsqueeze(0).unsqueeze(0)

    def rotate_half(x: torch.Tensor) -> torch.Tensor:
        x1, x2 = x[..., : x.shape[-1] // 2], x[..., x.shape[-1] // 2 :]
        return torch.cat((-x2, x1), dim=-1)

    return q * cos + rotate_half(q) * sin, k * cos + rotate_half(k) * sin


class Qwen2Attention(nn.Module):
    def __init__(self, cfg: dict):
        super().__init__()
        self.num_heads    = cfg["num_attention_heads"]
        self.num_kv_heads = cfg["num_key_value_heads"]
        self.head_dim     = cfg["hidden_size"] // self.num_heads
        D = cfg["hidden_size"]
        # attention_bias=None in config means "yes, use bias" (Qwen2.5 default)
        qkv_bias = cfg.get("attention_bias") is not False
        self.q_proj = nn.Linear(D, self.num_heads    * self.head_dim, bias=qkv_bias)
        self.k_proj = nn.Linear(D, self.num_kv_heads * self.head_dim, bias=qkv_bias)
        self.v_proj = nn.Linear(D, self.num_kv_heads * self.head_dim, bias=qkv_bias)
        self.o_proj = nn.Linear(self.num_heads * self.head_dim, D,    bias=False)

    def forward(self, x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
        B, T, _ = x.shape
        d = self.head_dim

        q = self.q_proj(x).view(B, T, self.num_heads,    d).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.num_kv_heads, d).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.num_kv_heads, d).transpose(1, 2)

        q, k = _apply_rope(q, k, cos, sin)

        # GQA: each KV head serves (num_heads / num_kv_heads) query heads
        reps = self.num_heads // self.num_kv_heads
        k = k.repeat_interleave(reps, dim=1)
        v = v.repeat_interleave(reps, dim=1)

        out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        return self.o_proj(out.transpose(1, 2).reshape(B, T, -1))


class Qwen2MLP(nn.Module):
    def __init__(self, cfg: dict):
        super().__init__()
        self.gate_proj = nn.Linear(cfg["hidden_size"], cfg["intermediate_size"], bias=False)
        self.up_proj   = nn.Linear(cfg["hidden_size"], cfg["intermediate_size"], bias=False)
        self.down_proj = nn.Linear(cfg["intermediate_size"], cfg["hidden_size"], bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # SwiGLU: gated linear unit with SiLU activation
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


class Qwen2DecoderLayer(nn.Module):
    def __init__(self, cfg: dict):
        super().__init__()
        self.self_attn                = Qwen2Attention(cfg)
        self.mlp                      = Qwen2MLP(cfg)
        self.input_layernorm          = RMSNorm(cfg["hidden_size"], cfg["rms_norm_eps"])
        self.post_attention_layernorm = RMSNorm(cfg["hidden_size"], cfg["rms_norm_eps"])

    def forward(self, x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
        x = x + self.self_attn(self.input_layernorm(x), cos, sin)
        x = x + self.mlp(self.post_attention_layernorm(x))
        return x


class Qwen2Model(nn.Module):
    def __init__(self, cfg: dict):
        super().__init__()
        self.embed_tokens = nn.Embedding(cfg["vocab_size"], cfg["hidden_size"])
        self.layers       = nn.ModuleList(
            [Qwen2DecoderLayer(cfg) for _ in range(cfg["num_hidden_layers"])]
        )
        self.norm = RMSNorm(cfg["hidden_size"], cfg["rms_norm_eps"])


class Qwen2ForCausalLM(nn.Module):
    def __init__(self, cfg: dict):
        super().__init__()
        self.model   = Qwen2Model(cfg)
        self.lm_head = nn.Linear(cfg["hidden_size"], cfg["vocab_size"], bias=False)

        head_dim = cfg["hidden_size"] // cfg["num_attention_heads"]
        cos, sin = _precompute_rope(
            head_dim,
            cfg.get("max_position_embeddings", 32768),
            cfg.get("rope_theta", 1_000_000.0),
        )
        # Not in the HF checkpoint — precomputed here, loaded via strict=False
        self.register_buffer("_rope_cos", cos)
        self.register_buffer("_rope_sin", sin)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        T = input_ids.shape[1]
        x = self.model.embed_tokens(input_ids)
        # Cast rope to match activation dtype (bfloat16) and device
        cos = self._rope_cos[:T].to(dtype=x.dtype, device=x.device)
        sin = self._rope_sin[:T].to(dtype=x.dtype, device=x.device)
        for layer in self.model.layers:
            x = layer(x, cos, sin)
        return self.lm_head(self.model.norm(x))  # [B, T, vocab_size]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def _load_weights(model_id: str) -> dict:
    """Fetch weights from HF Hub cache. Handles single-file and multi-shard checkpoints."""
    try:
        path = hf_hub_download(repo_id=model_id, filename="model.safetensors")
        return load_file(path)
    except Exception:
        idx_path = hf_hub_download(repo_id=model_id, filename="model.safetensors.index.json")
        with open(idx_path) as f:
            shards = sorted(set(json.load(f)["weight_map"].values()))
        state: dict = {}
        for shard in shards:
            state.update(load_file(hf_hub_download(repo_id=model_id, filename=shard)))
        return state


def load_model(model_id: str, device: str, verbose: bool):
    cfg_path = hf_hub_download(repo_id=model_id, filename="config.json")
    with open(cfg_path) as f:
        cfg = json.load(f)

    state = _load_weights(model_id)
    ckpt_dtype = next(iter(state.values())).dtype  # bfloat16 for all Qwen2.5 checkpoints

    # Cast to checkpoint dtype BEFORE load_state_dict so parameters stay bfloat16.
    # Without this, the module initialises in float32 and load_state_dict upcasts
    # every weight — producing wrong numerics at inference time.
    model = Qwen2ForCausalLM(cfg).to(ckpt_dtype)
    # strict=False: _rope_cos/_rope_sin are in the model but not in the HF checkpoint
    model.load_state_dict(state, strict=False)
    # Qwen2.5 uses weight tying: lm_head shares embed_tokens weights.
    # The checkpoint stores only model.embed_tokens.weight, so we tie manually.
    if "lm_head.weight" not in state:
        model.lm_head.weight = model.model.embed_tokens.weight
    model.to(device).eval()

    if verbose:
        total = sum(p.numel() for p in model.parameters())
        dtype = next(model.parameters()).dtype
        print(f"[model] {model_id}")
        print(f"        device={device}  dtype={dtype}  params={total / 1e6:.0f}M")
        print(f"        layers={cfg['num_hidden_layers']}  heads={cfg['num_attention_heads']}"
              f"  kv_heads={cfg['num_key_value_heads']}  vocab={cfg['vocab_size']}")

    return model, cfg


def load_tokenizer(model_id: str):
    tok_path = hf_hub_download(repo_id=model_id, filename="tokenizer.json")
    tok      = Tokenizer.from_file(tok_path)
    vocab    = tok.get_vocab()
    im_start = vocab["<|im_start|>"]
    im_end   = vocab["<|im_end|>"]
    eos_id   = vocab.get("<|endoftext|>", im_end)
    return tok, im_start, im_end, eos_id


# ---------------------------------------------------------------------------
# Chat template + generation
# ---------------------------------------------------------------------------


def apply_chat_template(user_text: str, verbose: bool) -> str:
    # Hardcoded ChatML format — the exact string that
    # AutoTokenizer.apply_chat_template() renders for Qwen2.5.
    # Writing it explicitly makes the template structure visible.
    prompt = (
        f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
        f"<|im_start|>user\n{user_text}<|im_end|>\n"
        f"<|im_start|>assistant\n"
    )
    if verbose:
        print(f"\n[chat template] {len(prompt)} chars:")
        print("  " + repr(prompt[:200]) + ("..." if len(prompt) > 200 else ""))
    return prompt


def generate(
    model: Qwen2ForCausalLM,
    input_ids: torch.Tensor,
    max_new_tokens: int,
    temperature: float,
    eos_id: int,
    verbose: bool,
) -> list:
    tokens   = input_ids.clone()
    n_prompt = tokens.shape[1]

    if verbose:
        print(
            f"\n[generate] prompt={n_prompt} tokens  max_new={max_new_tokens}"
            f"  temp={temperature}"
            f"\n           no KV cache — each step re-runs the full forward pass"
        )

    t0 = time.perf_counter()
    with torch.inference_mode():
        for _ in range(max_new_tokens):
            logits      = model(tokens)          # [1, T, vocab]
            next_logits = logits[0, -1, :]       # [vocab] — last position only
            if temperature > 0:
                probs      = torch.softmax(next_logits / temperature, dim=-1)
                next_token = torch.multinomial(probs, num_samples=1)
            else:
                next_token = torch.argmax(next_logits, keepdim=True)
            tokens = torch.cat([tokens, next_token.unsqueeze(0)], dim=1)
            if next_token.item() == eos_id:
                break

    elapsed = time.perf_counter() - t0
    n_new   = tokens.shape[1] - n_prompt
    if verbose:
        print(f"[generate] {n_new} new tokens in {elapsed:.1f}s  ({n_new / elapsed:.1f} tok/s)")

    return tokens[0, n_prompt:].tolist()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Pure PyTorch inference: hand-coded Qwen2 nn.Module + explicit for-loop"
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, metavar="MODEL_ID",
        help=f"HuggingFace Qwen2.5 model ID (default: {DEFAULT_MODEL})",
    )
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, metavar="TEXT")
    parser.add_argument(
        "--max-new-tokens", type=int, default=128, metavar="N",
        help="Max tokens to generate (default: 128 — lower than demo 13's 256 "
             "because no KV cache means re-running the full forward pass each step)",
    )
    parser.add_argument("--temperature", type=float, default=0.0, metavar="T")
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Show architecture details, weight loading, tokenization, and generation stats",
    )
    args = parser.parse_args()

    device = os.environ.get("DEVICE") or (
        "mps"  if torch.backends.mps.is_available() else
        "cuda" if torch.cuda.is_available()          else
        "cpu"
    )
    if args.verbose:
        print(f"[device] {device}")

    print(f"Loading {args.model} (reads from HF cache — no re-download if demo 13 ran first)...")
    model, _   = load_model(args.model, device, verbose=args.verbose)
    tok, im_start, im_end, eos_id = load_tokenizer(args.model)

    prompt  = apply_chat_template(args.prompt, verbose=args.verbose)
    encoded = tok.encode(prompt)
    ids     = torch.tensor([encoded.ids], dtype=torch.long, device=device)

    if args.verbose:
        n       = ids.shape[1]
        first10 = [tok.decode([t]) for t in encoded.ids[:10]]
        print(f"\n[tokenizer] prompt → {n} tokens")
        print(f"[tokenizer] first 10: {first10}")
        print(f"\n[prompt] {args.prompt}")

    print(f"\nGenerating (max_new_tokens={args.max_new_tokens}, temperature={args.temperature})...\n")

    new_ids  = generate(model, ids, args.max_new_tokens, args.temperature, eos_id, verbose=args.verbose)
    special  = {im_start, im_end, eos_id}
    response = tok.decode([t for t in new_ids if t not in special])

    print("=" * 60)
    print("RESPONSE:")
    print(response)
    print("=" * 60)


if __name__ == "__main__":
    main()
