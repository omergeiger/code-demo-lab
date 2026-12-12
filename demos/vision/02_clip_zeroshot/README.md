# Demo 02 — CLIP Zero-shot Image Classification

Classify any image against a set of text labels you define at runtime — no training, no fixed label set.

**Model:** CLIP ViT-B/32 (`openai/clip-vit-base-patch32`)  
**Size:** ~600 MB (downloaded once from HuggingFace Hub)  
**Trained on:** ~400 million (image, text) pairs scraped from the web (WIT — WebImageText)  
**Hardware:** runs on MPS (Apple Silicon) or CPU; MPS gives ~5–10× speedup over CPU

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default — downloads a COCO sample image, uses 10 built-in labels
.venv/bin/python classify.py

# Custom image
.venv/bin/python classify.py path/to/photo.jpg

# Custom labels (zero-shot means you pick them)
.venv/bin/python classify.py path/to/photo.jpg --labels "a sunset, a cityscape, a mountain, a beach"
```

## First-run expectations

- Model weights (~600 MB) download from HuggingFace Hub on first run, cached in `~/.cache/huggingface/`
- Subsequent runs load from cache (~3–5 s on MPS)
- Inference for a single image + 10 labels: ~0.2 s on MPS

## Output

Prints a ranked probability table to stdout and saves `output.jpg` — the input image with a bar overlay showing top-5 probabilities.

---

## Model Background

### What problem CLIP solves

Traditional image classifiers are trained to predict from a **fixed label vocabulary** (e.g. ImageNet's 1000 classes). Adding a new class means collecting data and retraining. CLIP removes this constraint by jointly learning image and text representations in a **shared embedding space** — any text description you can write becomes a valid class at inference time.

### Architecture

CLIP consists of two independent encoders trained together:

| Component | Architecture | Role |
|-----------|-------------|------|
| Image encoder | Vision Transformer (ViT-B/32) | Embeds image → 512-d vector |
| Text encoder | Transformer (63M params) | Embeds text prompt → 512-d vector |

**Training objective:** contrastive loss over a batch of N (image, text) pairs. The model maximizes cosine similarity for matched pairs and minimizes it for the N²−N unmatched pairs. This forces both encoders to agree on what "a photo of a dog" and an actual dog photo mean.

**ViT-B/32 specifics:** the image is split into 32×32 patches (hence `/32`), flattened, and processed by a 12-layer transformer. The patch size is the main resolution/speed knob — smaller patches (e.g. `/16`) see more detail but are slower.

### Model variants

| Variant | Patch size | Params | CLIP score (ImageNet 0-shot) |
|---------|-----------|--------|------------------------------|
| ViT-B/32 | 32×32 | ~150M | ~63% top-1 |
| ViT-B/16 | 16×16 | ~150M | ~68% top-1 |
| ViT-L/14 | 14×14 | ~430M | ~75% top-1 |
| ViT-L/14@336 | 14×14, 336px input | ~430M | ~76% top-1 |

B/32 is the standard starting point: fast, small, good enough for most prototyping. Step up to L/14 when accuracy matters.

### Training data

WIT (~400M pairs) was collected by pairing publicly available images with their surrounding alt-text, captions, and titles. Coverage skews toward English-language web content — predominantly Western subjects, consumer photography, and popular-culture imagery. Performance degrades on:
- Medical/scientific imagery (rare in web scrapes)
- Non-Western cultural contexts
- Abstract or highly stylized art
- Very fine-grained distinctions (e.g. dog breed identification)

### What CLIPProcessor produces

`processor(text=labels, images=image, ...)` returns a dict with three tensors, all moved to the target device:

**`pixel_values` — shape `[1, 3, 224, 224]`**

The image after preprocessing: resized to 224×224, split into RGB channels, and normalized per-channel using CLIP's training statistics (mean `[0.48, 0.46, 0.41]`, std `[0.27, 0.27, 0.27]`). Values come out as negative floats (e.g. `-0.99`, `-1.61`) — those are dark pixels after the shift. The leading `1` is the batch dimension.

**`input_ids` — shape `[N_labels, max_token_len]`**

One row per label, tokenized into integer IDs from CLIP's vocabulary. Every sequence is wrapped with special tokens:
- `49406` = `<|startoftext|>` (always first)
- `49407` = `<|endoftext|>` (end of sequence / padding)

Shorter labels are padded with `49407` to match the longest label's length.

**`attention_mask` — shape `[N_labels, max_token_len]`**

`1` for real tokens, `0` for padding positions. The transformer's self-attention uses this to ignore padding when computing label embeddings — without it, padded positions would corrupt the output.

```
image  →  resize → normalize → float tensor [1, 3, 224, 224]
labels →  tokenize → pad to equal length  → int tensor [N, L]
                  +  build attention mask → int tensor [N, L]
```

### What CLIPModel produces

`model(**inputs)` returns a `CLIPOutput` with five fields:

**`logits_per_image` — shape `[1, N_labels]`**

The core result. Each value is the dot product between the image embedding and that label's text embedding, scaled by CLIP's learned temperature (~100×). Higher = more similar. This is what gets softmaxed to produce probabilities.

```
[18.59, 18.98, 21.65, ...]  →  index 2 highest  →  "a sporting event"
```

**`logits_per_text` — shape `[N_labels, 1]`**

The same values transposed. Useful when you have multiple images and want to ask "which image best matches this label?" Not used in single-image classification.

**`image_embeds` — shape `[1, 512]`**

The image encoded as a 512-dimensional vector by the ViT. This is the reusable artifact — store it once and compare against any number of text labels later without re-running the vision encoder.

**`text_embeds` — shape `[N_labels, 512]`**

One 512-d vector per label. Stable for a given string — in production you'd precompute and cache these, then run only the image encoder at query time.

**`text_model_output` / `vision_model_output`**

Raw internals from each transformer before the final projection to 512-d: `last_hidden_state` (every token's hidden state at the final layer) and `pooler_output` (the `[CLS]` token summary before projection). Only relevant for attention visualization or intermediate feature extraction.

**The full computation path:**

```
image_embeds (L2-norm) · text_embeds.T (L2-norm) × temperature → logits → softmax → probs
```

### Interpreting results

**Probabilities come from a softmax over your label set.** This is a closed-world probability — it answers "which of *these* labels best fits?" not "how confident am I that any label fits?" With 2 labels the scores sum to 1; with 100 labels they still sum to 1. Implications:

- Add a catch-all label like `"none of the above"` to detect out-of-distribution inputs
- The absolute probability value is less meaningful than the ranking; a 60% score with 10 labels is very different from 60% with 2 labels
- Prompt phrasing matters: `"a photo of a dog"` outperforms `"dog"` because CLIP was trained on natural-language captions, not terse keywords

**Cosine similarity** is the underlying metric before softmax — scores above ~0.25 typically indicate a reasonable match. The `logits_per_image` output is similarity scaled by a learned temperature parameter (~100×), which sharpens the distribution.

### Practical considerations

- **Prompt engineering:** prefix labels with `"a photo of"` for photographic content; use `"a drawing of"` or `"a painting of"` for artwork — this exploits the natural-language distribution CLIP saw during training
- **Resolution:** input images are resized to 224×224 (or 336×336 for the `@336` variant). Very small objects or fine-grained textures may be lost at this resolution
- **Fine-tuning:** OpenCLIP (open-source reimplementation) supports fine-tuning on custom datasets when zero-shot accuracy is insufficient. LoRA-based fine-tuning is practical on consumer GPUs
- **Export:** CLIP encoders export cleanly to ONNX for deployment; image and text encoders can be exported separately, which is useful when text embeddings are precomputed at index time
- **Embeddings as features:** CLIP image embeddings are strong general-purpose visual features — useful for retrieval, clustering, or as a frozen backbone for downstream classifiers
