# 01 - Gemini API Streaming Chat

Multi-turn CLI chat with Google's Gemini Flash using the `google-genai` Python SDK. Tokens stream to stdout as they arrive.

**Model:** `gemini-2.5-flash-lite` (free tier default) - Google's fastest, cheapest Gemini variant as of June 2026.  
**Hardware:** CPU (API call - no local GPU needed).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your Gemini API key:

```
GEMINI_API_KEY=your_key_here
```

Get a free key at `aistudio.google.com/apikey`. Create a new key there - AI Studio auto-provisions a Google Cloud project with free-tier quotas.

## Run

```bash
# Interactive chat (free-tier default: gemini-2.5-flash-lite)
python chat.py

# Use a different model
python chat.py --model gemini-2.5-flash

# Verbose mode (shows token chunks + usage stats)
python chat.py --verbose
```

**First run:** No model download - inference runs on Google's servers. Expect <1s latency per response.

**To list all models available to your key:**
```python
for m in client.models.list():
    print(m.name)
```

---

## Free Tier - What You Need to Know

### Getting a key

Create the key at `aistudio.google.com/apikey`. The "Billing Tier: Free tier" column next to your key is the authoritative confirmation you're on the free tier. Keys created in AI Studio auto-provision a `gen-lang-client-*` Google Cloud project with free-tier quotas.

### Quota propagation delay

New projects take **10-20 minutes** for free-tier quotas to be provisioned, even when the key shows "Free tier" in AI Studio. Until provisioned, the API returns:

```
429 RESOURCE_EXHAUSTED ... limit: 0
```

`limit: 0` (not "limit exceeded") is the tell - it means quotas haven't been written yet, not that you've used them up. Wait and retry.

### Which models are actually free

As of June 2026, `gemini-1.5-*` models no longer exist in the API. The available free-tier models are in the `gemini-2.x` and `gemini-2.5.x` families. `gemini-2.0-flash` (without `-lite`) requires billing enabled despite being listed. `gemini-2.5-flash-lite` is the safe free-tier default.

The model list changes - always verify with `client.models.list()` rather than guessing names.

### Authoritative usage limits

Do not rely on cached or remembered numbers - Google updates rate limits frequently. Check the live docs:

- **Rate limits by model** (RPM, TPD, TPM): `ai.google.dev/gemini-api/docs/rate-limits`
- **Pricing and free tier thresholds**: `ai.google.dev/gemini-api/docs/pricing`
- **Your live quota consumption**: `ai.dev/rate-limit`

---

## Model Background

### What it solves

Gemini Flash is a general-purpose instruction-following model. It sits in the same category as GPT-4o-mini and Claude Haiku: fast, cheap, capable enough for most tasks. "Flash" models prioritize latency and throughput over raw benchmark scores.

### Architecture

Gemini models use a decoder-only transformer with modifications for multimodality. Key design choices:
- **Multi-query attention (MQA):** reduces KV cache memory; enables faster decoding at scale
- **SoViT visual encoder** (for multimodal variants): processes image patches into tokens that are fused with text in the same embedding space
- **Speculative decoding** on Google's serving infrastructure: a smaller "draft" model generates candidate tokens that the main model verifies in parallel, cutting wall-clock latency without changing output distribution

### Model variants

| Variant | Speed | Quality | Notes |
|---------|-------|---------|-------|
| `gemini-2.5-flash-lite` | Fastest | Good | Default here; free tier |
| `gemini-2.5-flash` | Fast | Better | Free tier (rate-limited) |
| `gemini-2.5-pro` | Slower | Best | Paid |
| `gemini-2.0-flash` | Fast | Good | Previous gen; requires billing |

### Training data

Google's proprietary web crawl + curated datasets, with reinforcement learning from human feedback (RLHF) and alignment techniques. Google does not publish dataset composition in detail.

### Key concepts for this demo

- **Streaming:** `generate_content_stream()` yields `GenerateContentResponse` chunks as the model decodes. Each chunk has a `.text` field with the incremental token(s). The final chunk carries `usage_metadata` with prompt/candidate/total token counts.
- **History format:** The `google-genai` SDK expects a list of `{"role": "user"|"model", "parts": [{"text": "..."}]}` dicts. Maintaining this list yourself gives you explicit control over the context window.
- **Stateless API:** Each call sends the full conversation history. There is no server-side session - you own the state.

### Practical considerations

- **Rate limits:** Check `ai.google.dev/gemini-api/docs/rate-limits` for current numbers - do not hardcode assumed limits.
- **Context window:** 1M tokens - effectively unlimited for chat. Cost (and latency) scales with total tokens sent per call, so trim history for long conversations in production.
- **Switching models:** Change `DEFAULT_MODEL` or pass `--model` - the SDK and history format are identical across all Gemini variants.
- **Multimodal:** Flash natively accepts images. Pass `{"inline_data": {"mime_type": "image/jpeg", "data": base64_bytes}}` as an additional part in the user message.
