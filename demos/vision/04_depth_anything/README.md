# Demo 4 — Monocular Depth Estimation: Depth Anything v2

Runs Depth Anything v2 Small on an image and saves a colorized depth map side-by-side with the original.

**Model:** Depth Anything v2 Small (~25M params, ~98 MB weights; relative affine-invariant depth)  
**Trained on:** DA-2M synthetic + unlabeled real data blend (see Background)  
**Hardware:** Auto-selects MPS on Apple Silicon; falls back to CPU

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Use the sample image (downloaded on first run)
python depth.py

# Use your own image
python depth.py path/to/image.jpg
```

Output is saved to `output.jpg` (original | depth map, side by side).  
Depth statistics are printed to stdout.

On first run, model weights (~98 MB) are downloaded from HuggingFace and cached in `~/.cache/huggingface`. The sample image is downloaded if absent. Inference on a 1280×720 image takes ~1–2 s on M2 MPS.

---

## Model Background

### Problem: Monocular Depth Estimation

Depth estimation recovers per-pixel distance from a single RGB image — no stereo rig, no LiDAR, no structured light. It is an ill-posed problem (scale is ambiguous without additional constraints), so monocular models learn priors over scene geometry from large-scale training data. Output is typically **relative depth** (ordinal: near vs. far) rather than **metric depth** (absolute meters), unless the model is explicitly trained for metric prediction.

Depth maps feed into: 3D reconstruction, novel view synthesis, augmented reality, robot navigation, and video effects (background blur, depth-of-field).

### Depth Anything v2

Released by the DepthAnything team (2024), v2 is a **dense prediction transformer** built on the **DPT (Dense Prediction Transformer)** architecture with a **DINOv2 ViT encoder**. Key improvements over v1:

- **Synthetic pre-training** — v2 uses high-quality synthetic data (Hypersim, Virtual KITTI, etc.) to establish fine-grained ordinal relationships before real-data fine-tuning. V1 trained only on pseudo-labeled real images, which inherit noisy pseudo-labels. This is the headline change: sharper, more coherent depth on thin structures and object boundaries.
- **Richer unlabeled real data** — 62 M unlabeled frames are used for teacher–student self-distillation, providing diversity without requiring annotation.
- **Metric depth variants** — v2 also ships metric-depth versions fine-tuned on NYUv2 (indoor) and KITTI (outdoor), trading generality for absolute scale on specific domains.

### Architecture

| Component | Choice | Why it matters |
|-----------|--------|----------------|
| Encoder | DINOv2 ViT (S/B/L/G) | Self-supervised ViT features generalize well to unseen scene types |
| Decoder | DPT (reassemble + fusion) | Combines patch tokens at 4 scales → dense output; better than a plain ViT head |
| Loss | Scale-and-shift invariant (`SSI`) | Trains on mixed datasets with incompatible depth scales |
| Output | Single-channel relative depth map | Higher = farther (plasma colormap: yellow = near, dark purple = far) |

The **SSI loss** is central: it normalizes prediction and target by their median and mean absolute deviation, making the loss scale-invariant. This is what allows training across datasets with different camera types and units.

### Model Variants

| Variant | Encoder | Params | Rel. δ1 (mixed) | Notes |
|---------|---------|--------|-----------------|-------|
| Small | ViT-S | 24M | — | Used in this demo (~98 MB) |
| Base | ViT-B | 97M | — | Good quality/speed tradeoff |
| Large | ViT-L | 335M | — | Best quality |
| Giant | ViT-G | 1.3B | — | Research tier |

(δ1 = % pixels with relative error < 1.25; mixed-dataset aggregate not publicly tabulated per variant for v2.)

Metric-depth variants (`Depth-Anything-V2-Metric-Indoor-*`, `Metric-Outdoor-*`) are fine-tuned from the above and output depth in meters within a fixed range.

### Training Data

| Stage | Data | Purpose |
|-------|------|---------|
| Synthetic pre-train | ~595k images (Hypersim, V-KITTI, etc.) | Ground-truth dense depth; teaches fine ordinal structure |
| Unlabeled real (teacher–student) | 62M frames across diverse scenes | Scale and diversity; pseudo-labels from teacher |
| Fine-tune | ~74k labeled real images (MiX-6 blend) | Domain alignment |

Known gaps: synthetic-to-real transfer can fail on highly specular or transparent surfaces (mirrors, glass, water), which are under-represented in synthetic data.

### Key Concepts

**Relative vs. metric depth** — This demo outputs relative depth: values are proportional to scene depth but carry no unit. The range printed (`depth.min – depth.max`) is in arbitrary units. For metric depth (meters), use the `-Metric-Indoor` or `-Metric-Outdoor` variants with appropriate `max_depth` clipping.

**Scale-and-shift invariant (SSI) loss** — normalizes prediction and ground truth independently before computing error. Consequence: you cannot directly compare raw depth values across different images; only ordinal relationships are meaningful.

**Affine-invariant depth** — a related formulation where the model is invariant to both scale and additive shift. Relevant when reading papers that compare Depth Anything to competitors like MiDaS or ZoeDepth.

**DPT decoder** — reassembles ViT patch tokens at 4 resolution stages (1/4, 1/8, 1/16, 1/32 of input), then fuses them with learned convolutions. This recovers spatial detail that a plain ViT classification head would lose.

### Practical Considerations

- **Output is relative** — do not compare absolute depth values across images; only use for tasks where ordinal structure (A is closer than B) is sufficient.
- **Colormap convention** — `plasma` maps low depth values (near) to yellow and high values (far) to dark purple. Swap `cm.plasma` for `cm.inferno` or `cm.magma` for alternatives.
- **Resolution** — the processor resizes input to 518×518 (ViT patch grid). Higher-resolution inputs are downscaled; fine details near texture boundaries may be lost.
- **Thin structures** — v2 Small handles wires, poles, and railings much better than MiDaS but still degrades on sub-pixel structures. Use Large or Giant for such cases.
- **Metric fine-tuning** — if you need absolute depth for a specific domain, fine-tune on ~1k labeled examples with metric ground truth; SSI pre-training provides an excellent starting point.
- **Export** — convert to ONNX via `torch.onnx.export` for deployment; the ViT encoder is ONNX-compatible. CoreML export requires the `coremltools` package.
