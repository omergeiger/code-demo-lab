# 13a - Pure PyTorch Inference (pivot of 13)

Pivot of demo 13 that replaces every HuggingFace `transformers` call with its raw PyTorch equivalent. Same model, same weights, different abstraction layer.

| demo 13 | demo 13a |
|---|---|
| `AutoModelForCausalLM` | hand-coded `nn.Module` stack |
| `model.generate()` | explicit Python `for` loop |
| `AutoTokenizer` | `tokenizers.Tokenizer` directly |
| `apply_chat_template()` | hardcoded ChatML f-string |
| `device_map="auto"` (accelerate) | `torch.backends.mps.is_available()` |

No `transformers` import anywhere. Weights load from the same HF Hub cache — no re-download.

**Model:** `Qwen/Qwen2.5-0.5B-Instruct` (default)  
**Libraries:** `torch`, `safetensors`, `tokenizers`, `huggingface_hub`  
**Hardware:** Apple Silicon MPS / CUDA / CPU (detected manually)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default — reads model from HF cache (no re-download after demo 13)
python run.py

# Verbose: architecture stats, chat template, token IDs, tok/s
python run.py --verbose

# Same flags as demo 13
python run.py --prompt "What is grouped query attention?"
python run.py --temperature 0.7
python run.py --max-new-tokens 64
python run.py --model Qwen/Qwen2.5-1.5B-Instruct
```

## What to expect

Output is similar to demo 13 but not guaranteed to be identical, even with the same prompt, temperature 0 and `--max-new-tokens` (note the default token limit is 128 here vs 256 in demo 13). Greedy decoding is deterministic within one implementation, but small numeric differences between the two implementations (operation order, precision, device kernels) can flip a near-tied token, and the texts diverge from there. In a test run the two outputs differed from the first sentence. Throughput is lower — roughly 3-5× slower — because there is no KV cache: each generation step re-runs the full forward pass over all tokens so far. See the README section below for details.

---

## What changed and why

### `AutoModelForCausalLM` → hand-coded `nn.Module`

`AutoModelForCausalLM.from_pretrained()` is a factory that:
1. Downloads `config.json`
2. Picks the right model class (here `Qwen2ForCausalLM`)
3. Calls `from_pretrained()` which loads the safetensors weights

Demo 13a does the same three steps manually:

```python
# Step 1
with open(hf_hub_download(model_id, "config.json")) as f:
    cfg = json.load(f)

# Step 2 — our hand-coded class
model = Qwen2ForCausalLM(cfg)

# Step 3
state = load_file(hf_hub_download(model_id, "model.safetensors"))
model.load_state_dict(state, strict=False)
```

The `nn.Module` subclasses (`Qwen2ForCausalLM`, `Qwen2Model`, `Qwen2DecoderLayer`, `Qwen2Attention`, `Qwen2MLP`, `RMSNorm`) are named to match HF exactly, which is why `load_state_dict` works without a key remapping step.

`strict=False` is needed because the model has two extra registered buffers (`_rope_cos`, `_rope_sin`) that are precomputed in `__init__` and not present in the checkpoint.

### `model.generate()` → explicit for-loop

HF `generate()` hides a lot of complexity. The essential loop is:

```python
with torch.inference_mode():
    for _ in range(max_new_tokens):
        logits      = model(tokens)          # full forward pass
        next_logits = logits[0, -1, :]       # last position only
        next_token  = torch.argmax(next_logits, keepdim=True)   # greedy
        tokens      = torch.cat([tokens, next_token.unsqueeze(0)], dim=1)
        if next_token.item() == eos_id:
            break
```

Two things HF's `generate()` adds that this loop omits:

**KV cache** — on each call, `transformers` saves the computed key/value tensors for past tokens and only runs the attention for the new token. Without the cache, the loop re-runs attention over the full sequence at every step, which is O(T²) in total attention computation. This is why demo 13a is slower. KV cache is the single biggest optimization in production inference engines.

**Sampling strategies** — beam search, top-k, top-p, repetition penalty, etc. This loop supports greedy (`argmax`) and temperature sampling (`softmax` + `multinomial`); everything else is omitted.

### `AutoTokenizer` → `tokenizers.Tokenizer`

`AutoTokenizer` is a Python wrapper around the `tokenizers` Rust library. The underlying `Tokenizer` object is directly accessible:

```python
# What AutoTokenizer does internally:
from tokenizers import Tokenizer
tok = Tokenizer.from_file("/path/to/tokenizer.json")

# Demo 13a fetches the file from HF Hub cache:
tok = Tokenizer.from_file(hf_hub_download(model_id, "tokenizer.json"))
```

The `apply_chat_template()` method in `transformers` renders a Jinja2 template stored in `tokenizer_config.json`. For Qwen2.5 the result is always the ChatML format, so demo 13a hardcodes it as an f-string — making the structure visible rather than hiding it in a template engine.

### `device_map="auto"` → manual device detection

`accelerate`'s `device_map="auto"` inspects hardware and assigns layers to devices. For a model that fits on one device (all Qwen2.5 models up to 3B on modern hardware), the equivalent is:

```python
device = (
    "mps"  if torch.backends.mps.is_available() else
    "cuda" if torch.cuda.is_available()          else
    "cpu"
)
model.to(device)
```

`accelerate` adds value for models that must be split across devices — not relevant here.

### Architecture details

The Qwen2.5 layer stack implemented in this demo:

```
nn.Embedding(vocab=151936, dim=896)   ← token IDs → dense vectors
  ↓
× 24  Qwen2DecoderLayer:
    RMSNorm(896)                       ← no mean subtraction, no bias; upcast to float32
    Qwen2Attention:
        nn.Linear(896 → 896*14, bias=True)   q_proj  (14 query heads)
        nn.Linear(896 → 896//7*2, bias=True) k_proj  (2 KV heads — GQA)
        nn.Linear(896 → 896//7*2, bias=False) v_proj
        repeat_interleave(k,v, 7×)           GQA expansion
        F.scaled_dot_product_attention        causal mask built-in
        nn.Linear(896 → 896, bias=False)     o_proj
    RMSNorm(896)
    Qwen2MLP (SwiGLU):
        nn.Linear(896 → 4864, bias=False)    gate_proj
        nn.Linear(896 → 4864, bias=False)    up_proj
        F.silu(gate) * up → nn.Linear(4864 → 896)  down_proj
  ↓
RMSNorm(896)
nn.Linear(896 → 151936, bias=False)   ← lm_head: hidden → logits
```

RoPE frequencies are precomputed once at init (`theta=1e6`, `max_seq=32768`) and stored as non-trained buffers. At each forward pass, `cos[:T]` and `sin[:T]` are sliced and applied inside each attention layer.
