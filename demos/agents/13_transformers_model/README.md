# 13 - In-process Transformers Inference

Shows what LLM inference actually is at the library level: load weights from HuggingFace Hub directly into this process, tokenize the prompt, run the autoregressive generation loop (forward pass → sample → repeat), and decode back to text. No HTTP server, no API key, no agent framework.

**Model:** `Qwen/Qwen2.5-0.5B-Instruct` (default) — swappable via `--model`  
**Library:** HuggingFace `transformers` + `accelerate`  
**Hardware:** Apple Silicon MPS / CUDA / CPU (auto-detected)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default: Qwen2.5-0.5B, downloads ~1 GB on first run
python run.py

# Custom prompt
python run.py --prompt "What is the difference between tokenization and embedding?"

# Show model internals: device, dtype, param count, token IDs, tok/s
python run.py --verbose

# Stochastic sampling (temperature > 0 enables sampling, 0 = greedy)
python run.py --temperature 0.7

# Swap to a larger model without code changes
python run.py --model Qwen/Qwen2.5-1.5B-Instruct
python run.py --model meta-llama/Llama-3.2-1B-Instruct   # gated: accept the license on HF and set HF_TOKEN
python run.py --model HuggingFaceTB/SmolLM2-1.7B-Instruct

# Control output length
python run.py --max-new-tokens 512
```

## What to expect

On first run, `transformers` downloads `Qwen2.5-0.5B-Instruct` (~1 GB safetensors shards) to `~/.cache/huggingface/hub/`. Subsequent runs load from cache. On Apple Silicon (MPS), generation runs at roughly 15-30 tok/s for a 0.5B model. With `--verbose` you can see the rendered chat template, the token IDs of the first 10 prompt tokens, and the throughput measurement.

---

## Model Background

### What this demo shows

Every serving abstraction — Ollama, vLLM, LM Studio, smolagents `TransformersModel` — is a wrapper around the same three operations this script performs directly:

1. **Weight loading** — `AutoModelForCausalLM.from_pretrained()` downloads or reads from disk, maps each tensor to the target device via `accelerate`, and builds the model graph in memory.
2. **Tokenization** — `AutoTokenizer` converts the prompt string to integer token IDs using the model's vocabulary (typically 50K-150K entries). The chat template wraps the raw prompt in the format the model was fine-tuned with (`<|im_start|>user`, etc.).
3. **Autoregressive generation** — `model.generate()` runs this loop:
   - Forward pass: feed all current tokens through the network → output logits (one float per vocab entry)
   - Sample: pick the next token from those logits (greedy: argmax; stochastic: softmax + sample)
   - Append the new token and repeat until EOS or `max_new_tokens`

What the serving layers add on top: batching multiple requests, KV cache reuse across requests, quantization for memory efficiency, and an HTTP API.

### device_map="auto" and accelerate

`device_map="auto"` delegates tensor placement to `accelerate`, which inspects available hardware:

| Hardware | Assigned device |
|---|---|
| NVIDIA CUDA GPU | `cuda:0` |
| Apple Silicon (M1/M2/M3) | `mps` |
| CPU only | `cpu` |

For models that fit in a single device's memory (all models in this demo), every layer goes to the same device. For large models (7B+), `accelerate` can split layers across GPU and CPU automatically.

### torch_dtype="auto"

Loads the model in the dtype stored in the checkpoint — typically `bfloat16` for modern instruct models. This halves memory vs. `float32` with no practical quality loss for inference. On CPU, falls back to `float32` if `bfloat16` is not supported.

### Qwen2.5 model family

Qwen2.5 (Alibaba, late 2024) is a dense decoder-only transformer family trained on 18T tokens of multilingual text and code. Instruct variants are RLHF fine-tuned.

| Variant | Params | Layers | Heads | Context | Size (bf16) |
|---|---|---|---|---|---|
| Qwen2.5-0.5B-Instruct | 494M | 24 | 14 | 32K | ~1.0 GB |
| Qwen2.5-1.5B-Instruct | 1.54B | 28 | 12 | 32K | ~3.1 GB |
| Qwen2.5-3B-Instruct | 3B | 36 | 16 | 32K | ~6.0 GB |
| Qwen2.5-7B-Instruct | 7B | 28 | 28 | 128K | ~14 GB |

Architecture notes:
- **GQA (Grouped Query Attention):** key/value heads are shared across query head groups, reducing KV cache memory without significant quality loss
- **RoPE positional encoding:** enables 32K context without a fixed position table
- **SwiGLU FFN:** gated linear unit activation; empirically stronger than ReLU at the same parameter count

### Temperature and sampling

`--temperature 0` (default) uses greedy decoding: always picks the highest-probability token. Produces deterministic, factual output. `--temperature 0.7` samples from the softmax distribution, producing more varied output at the cost of occasional hallucinations. For factual or structured tasks, greedy is generally better.

### When to use raw transformers vs. a serving layer

| Use case | Approach |
|---|---|
| Learn what inference is / offline dev | This demo — raw `transformers` |
| Single-user local usage | Ollama (wraps llama.cpp) |
| Multi-user concurrent serving | vLLM or TGI (continuous batching) |
| Agent framework with tool use | smolagents `TransformersModel` (wraps this) |

### smolagents TransformersModel connection

smolagents `TransformersModel` does exactly what this script does, but wraps it in the agent loop protocol:

```python
from smolagents import TransformersModel
model = TransformersModel(model_id="Qwen/Qwen2.5-1.5B-Instruct", device_map="auto")
# Internally: AutoModelForCausalLM.from_pretrained + AutoTokenizer + model.generate()
```

Note: `TransformersModel` for use in agent tool-calling loops (CodeAgent, ToolCallingAgent) requires a model that reliably emits structured output — in practice, 1.5B+ models. Sub-1B models can answer questions (as this demo shows) but cannot reliably follow agent output schemas.

### Practical notes

- **HF cache:** `~/.cache/huggingface/hub/`. Set `HF_HOME` to redirect. Models are shared across all projects — downloading once serves all.
- **First load is slow:** downloading safetensors shards takes as long as your connection allows. Subsequent loads (cache hit) take 1-5 seconds.
- **MPS limitations:** some operations fall back to CPU on MPS. Generation still works but may print warnings.
- **Gated models:** Llama-3.2 and Gemma-2 require accepting a license on HuggingFace and setting `HF_TOKEN`. Qwen2.5 and SmolLM2 are ungated.
