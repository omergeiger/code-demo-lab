# 06 - Ollama Local LLM Chat

Multi-turn CLI chat against a locally-running LLM via the Ollama REST API. No cloud API key needed - inference runs entirely on your machine.

**Model:** `qwen2.5-coder:32b` (default) - Alibaba's Qwen2.5-Coder, a 32-billion parameter **code-specialized** instruct model, stored as a 4-bit quantized GGUF (~20 GB). Also supported: `llama3.1:70b`, a 70B **generalist** (~42 GB). Any model visible in `ollama list` works. See [Which model to use](#which-model-to-use) for the distinction.  
**Hardware:** Apple Silicon (Metal GPU) or CPU. Tested on M2 Max with 64 GB unified memory.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ollama must be installed and running:
```bash
# Install: https://ollama.com
ollama serve                   # start the server (runs in background after install)
ollama pull qwen2.5-coder:32b  # ~20 GB download, one-time (default)
ollama pull llama3.1:70b       # ~42 GB, optional generalist alternative
```

## Run

```bash
# Default: qwen2.5-coder:32b (code-specialist), num_ctx=4096
python chat.py

# Generalist alternative for broad chat / world knowledge
python chat.py --model llama3.1:70b

# Smaller/faster model
python chat.py --model llama3.2:latest

# Larger context window (32b leaves headroom for 16384+ on 64 GB)
python chat.py --num-ctx 16384

# Verbose: shows request payload, raw chunk data, token throughput
python chat.py --verbose
```

**First run:** Model must already be pulled (`ollama pull <model>`). Loading the 32b into GPU takes ~3-4 seconds and streams at roughly 25-35 tok/s on M2 Max; the 70b takes ~6-8 seconds and streams at ~12-18 tok/s.

---

## Which model to use

The default is **`qwen2.5-coder:32b`** even though `llama3.1:70b` has more than twice the
parameters. Parameter count and *task-specialized capability* are different axes, and for
this repo's primary local-LLM use - coding and agentic work (e.g. driving Cline) - the
code-specialist wins despite being smaller.

| Axis | `qwen2.5-coder:32b` (default) | `llama3.1:70b` (alternative) |
|------|------------------------------|------------------------------|
| Specialization | **Code** (large code/repo training share) | **Generalist** (reasoning, world knowledge, chat) |
| Coding ability | ✅ Stronger - roughly GPT-4o-class on code, beats the 70b on code benchmarks despite fewer params | Decent, but coding isn't its focus |
| RAM (Q4 weights) | ✅ ~20 GB | ~42 GB |
| Speed on M2 Max | ✅ ~25-35 tok/s | ~12-18 tok/s |
| Context headroom on 64 GB | ✅ Comfortable to 16384+ | Tight - keep ≤8192 |
| Native context | 32K (extendable) | ✅ 128K |
| Best for | Code generation, editing, **agentic loops (Cline)** | Broad chat, reasoning over non-code domains, very long documents |

**Why the smaller model is the default:** an agent's job is read code → reason about code →
emit correct diffs → call tools. That's exactly where the specialist's training pays off,
while the 70b spends its extra capacity on knowledge that doesn't help edit a Python file.
The 70b only edges ahead when you need broad world knowledge woven into the task or its
128K native context for very large inputs.

---

## The Ollama model landscape

Ollama's library ([ollama.com/library](https://ollama.com/library)) hosts open-weight
models from many contributors; all of them run through the exact same
`ollama pull <name>` and the `chat.py` in this demo. Below is a practitioner's map of
the **major families as of early 2026**. It is a *living list* - tags, sizes, and new
releases change constantly, so always confirm against the library. Where a number is
approximate it's marked `~`.

> **Licensing matters for more than reading.** "Open weight" ≠ "open source" ≠ "free for
> any use". Several popular models carry use restrictions (non-commercial, MAU caps,
> acceptable-use policies). The per-family notes flag the license; verify before shipping
> anything built on one.

### Quick reference

| Family (contributor) | Category | Sizes in Ollama | Best for | License |
|----------------------|----------|-----------------|----------|---------|
| **Llama 3.1 / 3.3** (Meta) | General | 8B, 70B, 405B | All-round chat, reasoning, tool use | Llama Community |
| **Llama 3.2** (Meta) | Small + Vision | 1B, 3B; 11B/90B vision | Edge/on-device; image+text | Llama Community |
| **Qwen2.5** (Alibaba) | General | 0.5-72B | Strong all-round, multilingual, long context | Apache-2.0 (most sizes) |
| **Qwen2.5-Coder** (Alibaba) | Code | 0.5-32B | Coding & agents (this demo's default) | Apache-2.0 (most sizes) |
| **Qwen3** (Alibaba) | General + reasoning | 0.6B-32B, MoE 30B/235B | Hybrid "thinking" + chat, multilingual | Apache-2.0 |
| **Gemma 2 / 3** (Google) | General (+vision in 3) | 2B-27B | Quality-per-GB chat; Gemma 3 adds images | Gemma terms |
| **Mistral / Mixtral / Nemo / Small** (Mistral AI) | General + MoE | 7B, 12B, 22-24B, 8x7B, 8x22B | Fast Euro-multilingual, MoE efficiency | Apache-2.0 (open ones) |
| **Phi-3 / Phi-4** (Microsoft) | Small, reasoning-dense | 3.8B, 14B | Strong reasoning at tiny size | MIT |
| **DeepSeek-R1** (DeepSeek) | Reasoning | 1.5-70B distills, 671B full | Chain-of-thought, math, hard problems | MIT |
| **DeepSeek-Coder-V2** (DeepSeek) | Code (MoE) | 16B-lite, 236B | Coding, many languages | DeepSeek (commercial OK) |
| **Command-R / R+** (Cohere) | RAG / tool use | 35B, 104B | Retrieval-augmented gen, citations, tools | CC-BY-NC (non-commercial) |
| **Granite 3.x** (IBM) | General / enterprise | 2B, 8B (+MoE) | Permissive enterprise use, tool calling | Apache-2.0 |
| **StarCoder2** (BigCode) | Code | 3B, 7B, 15B | Code completion / FIM | OpenRAIL-M |
| **CodeLlama** (Meta) | Code (legacy) | 7B-70B | Older code tasks; superseded by Qwen-Coder | Llama Community |
| **SmolLM2 / TinyLlama** (HF / community) | Tiny | 135M-1.7B, 1.1B | Experiments, ultra-low-resource | Apache-2.0 |
| **LLaVA / moondream** (community) | Vision | 7B-34B; 1.8B | Image understanding, captioning | Apache/research |
| **nomic-embed-text / mxbai-embed-large** (Nomic / MixedBread) | Embeddings | ~137M-335M | Vector search, RAG retrieval | Apache-2.0 |

### General-purpose chat models

- **Llama 3.1 / 3.3 (Meta).** The reference open generalist. `8b` is the workhorse small
  model; `70b` (and 3.3's improved 70b) is a strong all-rounder rivaling much larger
  closed models on reasoning and tool use; `405b` is research-scale (needs a server, not
  a laptop). 128K context, multilingual, solid function calling. *Training:* ~15T tokens
  of web text, code, curated data; SFT + RLHF. *Known issues:* the **Llama Community
  License** is not fully open - it has an acceptable-use policy and a >700M-monthly-active-
  users clause; can be verbose and over-cautious; coding is good-not-great vs specialists.

- **Qwen2.5 (Alibaba).** Arguably the strongest open generalist family per parameter in
  this range; excellent multilingual coverage (esp. Chinese), strong math, up to ~128K
  context on larger sizes. Sizes 0.5B→72B cover everything from edge to server. *License:*
  **Apache-2.0 for most sizes**, but the `3b` and `72b` ship under the separate Qwen
  license - check before commercial use. *Known issues:* smaller sizes need explicit
  prompting for tool/JSON formats.

- **Qwen3 (Alibaba).** Newer hybrid line with a **"thinking" mode** you can toggle (emits
  reasoning before answering) plus efficient MoE variants (`30b-a3b`, `235b-a22b` activate
  only a few B params per token). Good if you want one model that does both quick chat and
  deeper reasoning. *License:* Apache-2.0. *Known issues:* thinking mode burns extra
  tokens/latency; MoE memory footprint is set by *total* params even though compute is low.

- **Gemma 2 / 3 (Google).** Best-in-class quality-per-GB at 9B/27B; Gemma 3 (4B+) adds
  **image understanding** (image-in, text-out - *not* image generation) and longer
  context. Clean, well-behaved outputs. *Training:* web + code, distilled
  from larger Gemini-family teachers. *License:* custom **Gemma terms** (commercial allowed
  with use restrictions). *Known issues:* historically heavier KV-cache memory growth with
  context; smaller multilingual coverage than Qwen.

- **Mistral family (Mistral AI).** `mistral:7b` is the classic fast small model; `mistral-
  nemo:12b` (with NVIDIA) extends context to 128K; `mistral-small` (22B/24B) is a strong
  mid-size; `mixtral:8x7b`/`8x22b` are **Mixture-of-Experts** - high throughput because
  only ~2 experts fire per token, but you still pay RAM for *all* experts. Strong European-
  language support. *License:* Apache-2.0 for the open releases (some newer ones are
  research-only - check the tag).

- **Phi-3 / Phi-4 (Microsoft).** "Small but dense" - trained heavily on **synthetic
  textbook-style data** to pack strong reasoning into 3.8B (Phi-3-mini) / 14B (Phi-4).
  Punch above their weight on math/logic. *License:* **MIT** (very permissive). *Known
  issues:* narrower world knowledge and weaker multilingual/creative writing - the
  synthetic-data tradeoff; can be brittle outside its trained distribution.

- **Granite 3.x (IBM).** Enterprise-focused, fully **Apache-2.0**, with good tool-calling
  and a documented data-provenance story (attractive when license/compliance is the
  deciding factor). Sizes are modest (2B/8B + MoE). *Known issues:* raw capability trails
  Qwen/Llama at the same size - you pick it for the license and governance, not the top score.

- **Command-R / Command-R+ (Cohere).** Purpose-built for **RAG and tool use** - strong at
  grounded, cited answers over retrieved documents. R+ (104B) is the flagship. *License:*
  **CC-BY-NC 4.0 - non-commercial only**, the biggest catch; great for research/internal
  prototyping, not for a product.

### Code-specialized models

- **Qwen2.5-Coder (Alibaba)** - this demo's default. See the [architecture
  section](#qwen25-coder-32b-architecture-default) above. Best open local coder in the
  7B-32B range; fill-in-the-middle and repo-level training. Apache-2.0 for most sizes.
- **DeepSeek-Coder-V2 (DeepSeek).** MoE coder; the `16b` lite variant is a practical
  laptop option, `236b` is server-scale. Very broad language coverage. Commercial-friendly
  license.
- **StarCoder2 (BigCode/HuggingFace).** Trained on the transparent, opt-out-respecting
  **The Stack v2** dataset - the pick when training-data provenance matters. Strong at
  completion/FIM, weaker as a chat/agent model. OpenRAIL-M license (use restrictions).
- **CodeLlama (Meta).** Largely **superseded** by Qwen2.5-Coder and DeepSeek-Coder;
  included because it's still widely referenced. Use only for legacy parity.

### Reasoning ("thinking") models

- **DeepSeek-R1 (DeepSeek).** RL-trained for explicit chain-of-thought; excels at math,
  logic, and hard multi-step problems, emitting a visible `<think>…</think>` block before
  the answer. *Critical known issue:* in Ollama, **`deepseek-r1:7b/8b/14b/32b/70b` are
  distillations** into Qwen/Llama backbones, *not* the real 671B R1 - the small tags are
  much weaker than headlines suggest; only `deepseek-r1:671b` is the full model (server-
  scale). *License:* MIT. *Tradeoff:* the thinking block consumes many tokens and latency -
  overkill for simple chat.
- **QwQ-32B (Alibaba).** Qwen's 32B reasoning model; competitive on math/code reasoning at
  a size that fits a 64 GB machine. Same "long thinking output" cost. Apache-2.0.

### Small / edge models

- **Llama 3.2 1B/3B**, **Gemma 2 2B**, **Phi-3-mini 3.8B**, **Qwen2.5 0.5-3B**,
  **SmolLM2 (135M-1.7B)**, **TinyLlama 1.1B**. Use these for on-device/offline,
  high-throughput pipelines, quick dev iteration, or when RAM is scarce. They run at
  60+ tok/s and load instantly. *Limitation:* shallow reasoning and world knowledge,
  more hallucination, weak long-context handling - fine for classification, extraction,
  routing, and simple chat; not for hard reasoning or agentic coding.

### Multimodal (vision) models

- **Llama 3.2-Vision (11B/90B)**, **LLaVA (7B/13B/34B)**, **moondream (1.8B)**,
  **Gemma 3 (4B+)**, **Qwen2-VL**. These accept images + text and reply in **text**
  (captioning, OCR-ish reading, visual Q&A) - image **in**, text **out**.
  *Note:* the `chat.py` in this demo is **text-only** - using a vision model requires
  sending base64 `images` in the message payload, which this script doesn't do.

> **Ollama does not generate images.** Every model here is text-out (vision models read
> images, they don't create them). Image *generation* is a different model class -
> diffusion models (Stable Diffusion, FLUX) - run on a different stack (ComfyUI, Draw
> Things, `diffusers`), not Ollama.

### Embedding models (not chat)

- **nomic-embed-text**, **mxbai-embed-large**, **all-minilm**, **bge-*** . These output
  vectors, not text - they power semantic search / RAG retrieval via `/api/embeddings`.
  *Common mistake:* trying to "chat" with them. They're a different tool entirely.

### How to pick - a short decision guide

1. **What's the task?**
   - *Coding / agentic loops* → `qwen2.5-coder:32b` (or `:14b` for less RAM).
   - *General chat, broad knowledge* → `llama3.1:70b` / `llama3.3:70b`, or `qwen2.5:32b`.
   - *Hard math/logic reasoning* → `qwq:32b` or a real DeepSeek-R1 (mind the distill caveat).
   - *RAG with citations* → Command-R+ (non-commercial) or a general model + your own retrieval.
   - *On-device / cheap & fast* → Llama 3.2 3B, Gemma 2 2B, Phi-3-mini.
   - *Images* → a vision model (and a richer client than this demo).
   - *Search/RAG vectors* → an embedding model.
2. **Will you ship it commercially?** Prefer **Apache-2.0 / MIT** (Qwen most sizes, Mistral
   open, Phi, Granite, DeepSeek-R1). Watch the catches: Llama's MAU clause, Gemma's terms,
   **Command-R's non-commercial** license.
3. **Does it fit your RAM?** At the default Q4 quant, budget **~0.6 GB per billion params**
   for weights, then add KV-cache for context (see the OOM table below). Rule of thumb on
   64 GB: ≤32B comfortable, 70B tight, 100B+ needs a bigger box. MoE models cost RAM for
   *total* params even though they're fast.
4. **Does it need to reason out loud?** Reasoning models (R1, QwQ, Qwen3-thinking) are
   stronger on hard problems but slower and token-hungry - don't use them for simple tasks.

---

## The num_ctx OOM Problem

A model's built-in default context window can be very large - `llama3.1:70b`'s is **131,072 tokens**. At that size the KV cache alone consumes ~40 GB of GPU memory on top of the ~42 GB model weights - exceeding 64 GB unified memory and causing a Metal OOM crash:

```
ggml_metal_synchronize: error: command buffer 0 failed with status 5
error: Insufficient Memory (kIOGPUCommandBufferCallbackErrorOutOfMemory)
```

This demo defaults to `num_ctx=4096`, which keeps the KV cache small and fits comfortably alongside the model weights. Because the default `qwen2.5-coder:32b` weights are only ~20 GB (vs ~42 GB for the 70b), it leaves far more memory for the KV cache - so you can run real coding-sized context (16384+) without risk. Practical guideline for 64 GB machines:

| num_ctx | KV cache, `qwen2.5-coder:32b` | Fits (~20 GB weights) | KV cache, `llama3.1:70b` | Fits (~42 GB weights) |
|---------|------|------|------|------|
| 4,096   | ~1 GB  | Yes      | ~1.3 GB | Yes            |
| 8,192   | ~2 GB  | Yes      | ~2.5 GB | Yes            |
| 16,384  | ~4 GB  | Yes      | ~5 GB   | Marginal       |
| 32,768  | ~8 GB  | Yes      | ~10 GB  | No (OOM crash) |
| 131,072 | ~32 GB | Marginal | ~40 GB  | No (OOM crash) |

Approximate, for an fp16 KV cache (Ollama's default): qwen2.5-coder:32b has 64 layers and 8 KV heads (~0.25 MB per token); llama3.1:70b has 80 layers and 8 KV heads (~0.31 MB per token).

KV cache size scales with: `layers * context_length * kv_heads * head_dim * 2 (K+V) * dtype_bytes`. The 32b's smaller weights are what move the safe ceiling up.

---

## Model Background

### What Ollama is

Ollama is a local model runner built on `llama.cpp`. It handles model downloading, quantization management, Metal/CUDA GPU offloading, and a persistent HTTP server. The REST API (`/api/chat`, `/api/generate`) is the interface - no Python SDK is needed.

The `/api/chat` endpoint follows the same message format as OpenAI's Chat Completions API (`role` + `content`), making it easy to swap providers.

### GGUF and Quantization

Models are stored as GGUF files - a binary format that packs weights, metadata, and tokenizer into one file. Ollama downloads quantized variants by default. Quantization reduces weight precision to save memory and increase throughput:

| Quant | Bits per weight | Size (70B) | Quality loss |
|-------|-----------------|------------|--------------|
| Q2_K  | ~2.6 bits       | ~26 GB     | Noticeable   |
| Q4_K_M | ~4.5 bits      | ~42 GB     | Minimal      |
| Q5_K_M | ~5.7 bits      | ~50 GB     | Very small   |
| Q8_0  | 8 bits          | ~74 GB     | Near-lossless |
| F16   | 16 bits         | ~140 GB    | None         |

`llama3.1:70b` defaults to Q4_K_M. Specify a variant with `ollama pull llama3.1:70b-instruct-q8_0`.

### Qwen2.5-Coder 32B Architecture (default)

- **Decoder-only transformer**, 64 layers, 5120 hidden dim, 40 attention heads
- **Grouped Query Attention (GQA):** 8 key-value heads shared across 40 query heads - keeps the KV cache small (the reason 16384+ context fits on 64 GB alongside ~20 GB of weights).
- **RoPE** positional encoding; native 32K context, extendable toward 128K via YaRN scaling.
- **SwiGLU** feed-forward activation.
- **Vocabulary:** ~152K tokens (BPE), tuned for code (whitespace/indentation handling).
- **Training focus:** a large share of pretraining is source code plus code-reasoning and fill-in-the-middle objectives. This specialization is why a 32B model matches or beats the 70B generalist on coding tasks - see [Which model to use](#which-model-to-use).

`qwen2.5-coder:32b` defaults to Q4_K_M (~20 GB). Smaller variants (`14b`, `7b`) trade quality for RAM/speed.

### Llama 3.1 70B Architecture (generalist alternative)

- **Decoder-only transformer**, 80 layers, 8192 hidden dim, 64 attention heads
- **Grouped Query Attention (GQA):** 8 key-value heads shared across 64 query heads. Reduces KV cache size by 8x vs standard multi-head attention - the reason the KV cache is ~400 MB at 8k context rather than ~3.2 GB.
- **RoPE positional encoding** with base frequency tuned to support 128k+ context
- **SwiGLU activation** in feed-forward layers
- **Vocabulary:** 128,256 tokens (tiktoken-style BPE)

### Training

Pretrained on ~15 trillion tokens of multilingual web text, code, and curated data. Fine-tuned with SFT + RLHF (DPO) to produce the instruct variant. Context length extended from 8k (original training) to 128k via continued training on long-context data.

### Practical considerations

- **Context budget:** At `num_ctx=4096`, a long conversation will hit the limit and truncate earlier turns. Increase `num_ctx` only as needed - each doubling roughly doubles KV cache memory.
- **Sampling:** Ollama defaults to `temperature=0.8`, `top_p=0.9`. Pass these in `options` to the REST API to control output randomness.
- **Swapping models:** Any `ollama list` model works with `--model`. Smaller models (`llama3.2:latest` at 2 GB) load instantly and run at 60+ tok/s. Useful for development.
- **OpenAI-compatible endpoint:** Ollama also exposes `/v1/chat/completions` - drop-in replacement for any OpenAI SDK client. Point `base_url` at `http://localhost:11434/v1` with `api_key="ollama"`.
