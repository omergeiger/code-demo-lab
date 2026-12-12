# Demo 3 — SAM Promptable Segmentation

Segment any object in an image by clicking a point or drawing a bounding box, using Meta's Segment Anything Model (ViT-B).

**Model:** SAM ViT-B — 91M parameters, ~375 MB checkpoint  
**Trained on:** SA-1B — 11M images, 1.1B masks  
**Hardware:** MPS (Apple Silicon) preferred, falls back to CPU

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default: point prompt at image center on the truck sample (downloaded on first run)
python segment.py

# Custom image, point prompt
python segment.py photo.jpg --point 320,240

# Custom image, bounding-box prompt
python segment.py photo.jpg --box 100,80,500,420
```

## First run

Downloads `sam_vit_b_01ec64.pth` (~375 MB) and `sample.jpg` on first run. MPS inference typically takes 2–5 s per image. Output is saved to `output.jpg`.

---

## Model Background

### What SAM solves

Classical segmentation models (Mask R-CNN, DeepLab) are trained on fixed category sets — they can't segment an object class they've never seen. SAM reframes segmentation as a *promptable* task: given any spatial cue (point, box, or coarse mask), the model segments the object the user is referring to, without any category knowledge. This enables zero-shot segmentation of arbitrary objects and makes SAM a general-purpose building block for downstream pipelines.

### Architecture

SAM has three components that are run in sequence:

| Component | Role | Key detail |
|---|---|---|
| **Image encoder** | Embeds the full image once | ViT (Vision Transformer) — computationally expensive but only run once per image |
| **Prompt encoder** | Embeds the spatial prompt | Points and boxes → positional encodings; coarse masks → conv embeddings |
| **Mask decoder** | Predicts masks from prompt + image tokens | Lightweight transformer with two-way attention; runs in milliseconds |

The separation of the heavy image encoder from the cheap mask decoder is intentional: in interactive use you encode once, then decode many times as the user refines their prompt — keeping the feedback loop fast.

**Multimask output:** For point prompts the intended object is ambiguous (a point on a tire could mean the tire, the wheel, or the whole truck). SAM predicts three candidate masks at different granularities and returns an IoU quality score for each; the caller picks the best or lets the user choose.

### Model variants

| Variant | Params | Checkpoint size | Relative speed |
|---|---|---|---|
| ViT-H (huge) | 636M | ~2.4 GB | Slowest, best masks |
| ViT-L (large) | 308M | ~1.2 GB | Balanced |
| **ViT-B (base)** | **91M** | **~375 MB** | **Fastest; used here** |

ViT-B is good enough for most interactive use cases. ViT-H noticeably improves mask quality on thin structures and cluttered scenes.

### Training data — SA-1B

SA-1B was built with a data engine: an initial SAM model was used to automatically annotate images, those annotations were reviewed and corrected by human annotators, and the improved model was used to annotate more data — three rounds total. The result is 1.1B masks across 11M high-resolution photos. The diversity is unusually broad (99.1% of images are licensed and privacy-preserving), but the dataset skews toward web photos and underrepresents medical imaging, satellite imagery, and microscopy.

### Interpreting results

- **Mask quality score (IoU estimate):** SAM predicts its own IoU against the true mask. Scores > 0.9 are reliable; scores < 0.7 often indicate prompt ambiguity or a poorly segmented object. Use this to filter or rank masks.
- **Multimask output:** Always use `multimask_output=True` for point prompts. For box prompts the bounding box disambiguates the object, so `multimask_output=False` is standard.
- **Resolution:** SAM internally resizes inputs to 1024×1024. Very small objects (<32 px) or very thin structures may be missed at ViT-B resolution.

### Practical notes

- **No fine-tuning needed** for most use cases — the model generalizes well. Fine-tune only when you need consistent segmentation of a specific object class at scale.
- **Prompt strategy:** Multiple positive points improve mask quality. Negative points (label=0) tell SAM which region to exclude — useful when two objects are adjacent.
- **Speed:** The bottleneck is `set_image()` (the ViT encoder). For batch workflows, encode once and run `predict()` multiple times.
- **Export:** SAM has an `automatic_mask_generator` mode that generates masks for every object in an image without prompts — useful for producing pseudo-labeled training data.
- **SAM 2 (2024):** Meta released SAM 2, which extends SAM to video by adding a memory module. It also improves image mask quality. The API is nearly identical; swap `segment_anything` for `sam2`.
