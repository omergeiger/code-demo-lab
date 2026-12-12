# Demo 5 — Feature Matching with LightGlue + SuperPoint

Detects and matches keypoints between two images of the same scene (different viewpoint or lighting). Draws match lines and saves a side-by-side visualization.

**Models:** SuperPoint (keypoint detector + descriptor) + LightGlue (matcher)  
**Weights:** downloaded automatically on first run (~50 MB total: SuperPoint ~5 MB, LightGlue ~45 MB)  
**Hardware:** MPS on Apple Silicon; falls back to CPU  
**Licenses:** LightGlue code and weights are Apache-2.0. The SuperPoint weights follow a separate, more restrictive license (see the [LightGlue README](https://github.com/cvg/LightGlue#license)); check it before any commercial use.  
**Sample images:** `sacre_coeur1.jpg` and `sacre_coeur2.jpg` come from the [LightGlue repository](https://github.com/cvg/LightGlue/tree/main/assets).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Use bundled sample images (Sacré-Cœur, two viewpoints)
python match.py

# Use your own images
python match.py path/to/image0.jpg path/to/image1.jpg
```

Output is saved to `output.jpg`. Keypoint counts and match count are printed to stdout.

On first run, SuperPoint and LightGlue weights are downloaded (~50 MB combined: SuperPoint ~5 MB, LightGlue ~45 MB); the two sample images ship with the repo (re-downloaded only if deleted). Inference on M2 takes 1–3 seconds.

---

## Model Background

### The Feature Matching Problem

Feature matching finds corresponding points between two images of the same scene — enabling geometric tasks like camera pose estimation, SLAM, panorama stitching, and visual localization. The classical pipeline is: detect keypoints → compute descriptors → match descriptors (nearest-neighbor) → filter outliers (RANSAC). LightGlue + SuperPoint is the learned end-to-end replacement for the detect+describe+match stages; RANSAC still runs downstream on the resulting correspondences.

### SuperPoint — Keypoint Detector & Descriptor

SuperPoint (Magic Leap, 2018) is a self-supervised, single-forward-pass network that simultaneously detects keypoints and computes 256-dim descriptors.

**Architecture:**
- VGG-like shared encoder (stride-8 downsampling)
- Two lightweight decoder heads:
  - **Detector head** — 65-class softmax over 8×8 cells (64 positions + "no keypoint"), produces a sparse heatmap
  - **Descriptor head** — dense 256-dim descriptor map, bicubic-interpolated at keypoint locations, L2-normalized

**Training — Homographic Adaptation:**
1. Pre-train on synthetic shapes (lines, boxes, polygons) — provides exact ground-truth keypoints.
2. Apply to real images (MS-COCO): warp with many random homographies, aggregate detector responses across warps to produce pseudo-labels.
3. Train descriptor head with metric loss: encourage descriptors to agree across homographic views.

This avoids the need for any 3D ground truth. The result is highly repeatable corner-like keypoints with view-invariant descriptors.

### LightGlue — Sparse Transformer Matcher

LightGlue (ETH Zürich, 2023) replaces nearest-neighbor matching and RANSAC-like filtering with a learned transformer that jointly reasons about all keypoints in both images.

**Architecture:**
- Per-image positional encoding of (x, y, score) for each keypoint
- Alternating **self-attention** layers (each image attends within itself) and **cross-attention** layers (image0 attends to image1 and vice versa)
- Final **matchability** MLP + optimal transport to assign matches

**Key innovations over SuperGlue:**
- **Adaptive depth (early exit):** if the matcher is already confident, it stops after fewer transformer layers rather than always running all layers.
- **Adaptive width (keypoint pruning):** keypoints unlikely to match anything are dropped from the attention computation in later layers — reduces quadratic attention cost.

Both features are controlled by `depth_confidence` and `width_confidence` thresholds (defaults: `0.95`/`0.95` in recent releases). Setting to `-1` disables them for deterministic output.

**Training data:**
- **MegaDepth** — 196 internet-reconstructed outdoor scenes with dense depth maps; ground-truth correspondences derived from SfM + depth reprojection
- **ScanNet** — indoor RGB-D sequences; correspondences from depth + known camera poses
- Loss: negative log-likelihood of ground-truth match assignments

### Model Variants

LightGlue works with multiple extractors. SuperPoint is the default; others trade off keypoint density, speed, and accuracy:

| Extractor | Descriptor dim | Keypoint style | Notes |
|-----------|---------------|----------------|-------|
| SuperPoint | 256 | Sparse, corner-like | Best overall for outdoor |
| DISK | 128 | Dense, learned | More matches, ~20% slower |
| ALIKED | 128 | Learned | Faster than DISK, similar accuracy |
| SIFT | 128 | Classical | Portable, no GPU required |

LightGlue itself has one weight file per extractor type (e.g. `superpoint_lightglue.pth`).

### Key Concepts

**Keypoint repeatability** — the fraction of keypoints in image A that re-appear in image B after a known transform. SuperPoint achieves >0.7 repeatability on HPatches (homography benchmark).

**Descriptor distance** — match quality is measured by L2 distance in descriptor space. The matchability head learns to additionally predict whether a reliable match exists at all (vs. background / occluded).

**Matching score** — `matches01["scores"]` gives a per-match confidence in [0, 1]. Filter on this for downstream tasks (e.g. keep only `score > 0.5` for RANSAC seed).

**Homography / Fundamental matrix** — downstream geometric verification (OpenCV `findHomography` / `findFundamentalMat` with RANSAC) uses the matched point pairs to estimate the geometric relationship between the two views and reject outliers. LightGlue reduces the inlier count needed for RANSAC to succeed.

### Practical Considerations

- **`max_num_keypoints`** — caps keypoints per image (default 2048 in original; 1024 here). More keypoints → more matches but slower O(N²) attention. For real-time use, 512 or 256 is common.
- **Resolution** — LightGlue is resolution-agnostic, but higher-res images expose more texture → more matches. `load_image(path, resize=1024)` rescales the long edge.
- **Adaptive pruning** — enabled by default in recent releases. For reproducible outputs (e.g. unit tests), disable with `LightGlue(features="superpoint", depth_confidence=-1, width_confidence=-1)`.
- **Indoor vs outdoor** — MegaDepth training biases toward outdoor scenes; ScanNet covers indoor. Both are in the training mix, but wide-baseline indoor matching (textureless walls) is harder.
- **Export** — TorchScript (`torch.jit.script`) is supported; ONNX export is experimental as of 2024.
