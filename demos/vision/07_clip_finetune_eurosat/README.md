# Demo 07 — CLIP Fine-tuning: Zero-shot vs Linear Probe on EuroSAT

Measures how much accuracy CLIP gains on satellite land-use classification when a linear probe is trained on top of its frozen image features, versus relying on zero-shot text matching alone.

**Model:** CLIP ViT-B/32 (`openai/clip-vit-base-patch32`)  
**Size:** ~600 MB (downloaded once from HuggingFace Hub)  
**Trained on:** ~400 million (image, text) pairs from the web (WIT — WebImageText)  
**Dataset:** EuroSAT RGB — 27k Sentinel-2 satellite patches, 10 land-use classes, ~90 MB  
**Hardware:** runs on MPS (Apple Silicon) or CPU; MPS recommended

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
.venv/bin/python finetune.py
```

## First-run expectations

- CLIP weights (~600 MB) download from HuggingFace Hub, cached in `~/.cache/huggingface/`
- EuroSAT dataset (~90 MB) downloads to `data/eurosat/` in this folder (gitignored)
- Feature extraction for 6,500 images: ~3–5 min on MPS
- Linear probe training (15 epochs): ~10 s
- Total first run: ~10–15 min (mostly downloads)

## Output

Prints an accuracy comparison table to stdout and saves `output.jpg` — a 5×4 grid of test images with color-coded zero-shot and linear-probe predictions (green = correct, red = wrong).

Expected results (seed 42; a fresh run gave):

```
==================================================
  Method                       Accuracy
--------------------------------------------------
  CLIP zero-shot                  37.6%
  Linear probe  (5k train)        82.5%
  Improvement                    +44.9%
==================================================
```

The improvement is in percentage points.

---

## Model Background

### What this demo measures

CLIP was pretrained on web-scraped (image, text) pairs. Satellite imagery is rare in web scrapes — CLIP has seen very few aerial/remote-sensing images and essentially no labeled examples of EuroSAT's land-use categories. This creates a **distribution gap** between CLIP's pretraining data and the downstream task.

Despite this gap, CLIP's visual features still encode useful information about land-use patterns, just not organized around the labels we care about. The linear probe measures how much task-relevant information is already present in the frozen representations.

### Zero-shot classification

CLIP's zero-shot path: encode a text prompt per class → compute cosine similarity between the image embedding and each text embedding → predict the most similar class. No training, no labeled images.

This works well when the downstream classes are represented in the pretraining distribution (e.g. common objects, animals, everyday scenes). For satellite imagery, the visual vocabulary CLIP learned doesn't map cleanly onto class descriptions like "a satellite image of herbaceous vegetation," so accuracy is modest (~40–50%).

### Linear probing

A **linear probe** freezes the backbone entirely and trains only a single linear layer (matrix multiply + bias) on top of the frozen features:

```
CLIP image encoder (frozen) → 512-d embedding → Linear(512, 10) → class logits
```

Training a linear layer on top of frozen features is the minimal test of whether a pretrained backbone contains useful information for a task. If a linear probe achieves high accuracy, the representations are linearly separable for the target classes — the relevant structure is already there, just compressed into CLIP's generic 512-d space.

Because the probe is just 512×10 + 10 parameters (5,130 total), it trains on 5,000 examples in seconds and is extremely data-efficient compared to fine-tuning the full 150M-parameter backbone.

### Why a linear probe often beats zero-shot here

Zero-shot requires the model to align visual features with specific text descriptions at inference time. The quality of this alignment depends heavily on how well the text prompts match the natural-language distribution CLIP saw during pretraining.

The linear probe bypasses this alignment step entirely — it learns a direct mapping from the feature space to labels from examples, so it doesn't need the features to "mean" the right thing in text space. This is a significant advantage when the classes are not well-represented in the pretraining text distribution.

### EuroSAT dataset

| Property | Value |
|----------|-------|
| Source | Sentinel-2 satellite (ESA Copernicus) |
| Images | 27,000 RGB patches, 64×64 px |
| Classes | 10 land-use types (AnnualCrop, Forest, Highway, Industrial, …) |
| Split used here | Seeded random sample of the 27,000 images: 5,000 for training the probe, 1,500 for testing |
| Publication | Helber et al. 2019 |

**License and citation:** EuroSAT is released under the MIT license ([phelber/EuroSAT](https://github.com/phelber/EuroSAT)); the underlying Sentinel-2 data falls under the [Copernicus Sentinel data terms](https://sentinel.esa.int/documents/247904/690755/Sentinel_Data_Legal_Notice). The tiles in `output.jpg` come from this dataset. If you use it, the authors ask you to cite:
- Helber, Bischke, Dengel, Borth. "EuroSAT: A Novel Dataset and Deep Learning Benchmark for Land Use and Land Cover Classification." IEEE JSTARS, 2019.
- Helber, Bischke, Dengel, Borth. "Introducing EuroSAT: A Novel Dataset and Deep Learning Benchmark for Land Use and Land Cover Classification." IGARSS 2018, pp. 204-207.

The small spatial resolution (64×64) and relatively coarse classes make EuroSAT achievable without large GPU budgets while still showing a dramatic pre/post-training gap.

### Fine-tuning strategies compared

| Strategy | What's trained | Params updated | Data needed | Risk |
|----------|---------------|----------------|-------------|------|
| Zero-shot | nothing | 0 | 0 labeled examples | none |
| Linear probe | head only | ~5k | hundreds–thousands | none (backbone untouched) |
| Full fine-tune | backbone + head | ~150M | tens of thousands | catastrophic forgetting |
| LoRA fine-tune | low-rank adapters | ~1–10M | thousands | low |

For most domain-adaptation tasks, **start with a linear probe** to establish a ceiling on what the frozen features can do. Only proceed to full fine-tuning (or LoRA) if the linear probe saturates and you have enough data to avoid forgetting.

### Practical considerations

- **Feature caching:** once extracted, the 512-d features are tiny — cache them to disk if iterating on probe architectures or hyperparameters
- **Prompt engineering still matters for zero-shot:** `"a satellite image of annual crop farmland"` typically outperforms `"AnnualCrop"` because CLIP's text encoder was trained on sentences, not category labels
- **OpenCLIP** (open-source reimplementation) exposes full fine-tuning APIs for CLIP; `transformers` does not include a CLIP fine-tuning trainer out of the box
- **LoRA for CLIP:** libraries like `peft` support LoRA on CLIP's vision transformer, cutting trainable parameters by ~100× vs full fine-tuning with minimal accuracy loss
- **Embeddings as features:** CLIP image embeddings are strong general-purpose visual features even outside the zero-shot setting — they power most image retrieval and visual search systems deployed today
