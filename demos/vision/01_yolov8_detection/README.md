# Demo 1 — YOLOv8 Object Detection

Runs YOLOv8n (nano) on an image and saves an annotated copy with bounding boxes, labels, and confidence scores.

**Model:** YOLOv8n (~6 MB weights, COCO 80 classes)  
**Hardware:** Ultralytics picks the device (CUDA if available, otherwise CPU; pass `device="mps"` in `detect.py` to use Apple Silicon)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Use the sample image (downloaded on first run)
python detect.py

# Use your own image
python detect.py path/to/image.jpg
```

Output is saved to `output.jpg`. Detections are printed to stdout.

On first run, `yolov8n.pt` weights are downloaded (~6 MB). The sample image (`sample.jpg`) is also downloaded if absent. Inference on a typical image takes under a second on M2.

---

## Model Background

### YOLO — You Only Look Once

YOLO is a family of single-stage object detectors. Unlike two-stage methods (e.g. Faster R-CNN) that first propose regions then classify them, YOLO processes the image once in a single forward pass — predicting bounding boxes and class probabilities simultaneously. This makes it significantly faster and well-suited for real-time applications.

### YOLOv8 Architecture

YOLOv8 (Ultralytics, 2023) introduced several improvements over prior versions:

- **Anchor-free detection head** — predicts box centers directly rather than offsets from predefined anchor boxes. Simplifies training and reduces hyperparameter tuning.
- **Decoupled head** — separates the classification and regression branches (vs. a shared head in earlier YOLO versions), which improves accuracy on both tasks.
- **C2f backbone block** — a refined CSP (Cross Stage Partial) bottleneck that improves gradient flow and feature reuse.
- **Task unification** — the same architecture supports detection, segmentation, pose estimation, and classification via swappable heads.

### Model Variants

YOLOv8 ships in five sizes, trading speed for accuracy:

| Variant | Params | mAP (COCO val) | Notes |
|---------|--------|----------------|-------|
| n (nano) | 3.2M | 37.3 | Used in this demo |
| s (small) | 11.2M | 44.9 | |
| m (medium) | 25.9M | 50.2 | |
| l (large) | 43.7M | 52.9 | |
| x (xlarge) | 68.2M | 53.9 | |

mAP = mean Average Precision @ IoU 0.50:0.95 on COCO val2017.

### Training Data — COCO

The pretrained weights were trained on [COCO (Common Objects in Context)](https://cocodataset.org), the standard benchmark for detection:

- 118k training images, 5k validation images
- **80 object classes** — everyday objects: people, vehicles, animals, furniture, food, etc.
- Annotations include bounding boxes, segmentation masks, and keypoints
- Images are naturally complex: multiple objects, occlusion, varied scales

The 80-class list covers common real-world objects but has notable gaps (e.g. no fine-grained categories, limited industrial objects). For out-of-distribution classes, fine-tuning is required.

### Key Concepts

**Confidence score** — the product of objectness (is there an object here?) and class probability. The `conf` values printed are this combined score.

**IoU (Intersection over Union)** — measures overlap between predicted and ground-truth boxes. Used both in NMS (below) and in evaluation metrics.

**NMS (Non-Maximum Suppression)** — post-processing step that removes duplicate detections for the same object by keeping the highest-confidence box and suppressing overlapping ones below an IoU threshold (default 0.45).

**mAP (mean Average Precision)** — standard detection metric. AP is computed per class as the area under the precision-recall curve; mAP averages across all classes. `mAP@0.5:0.95` averages over IoU thresholds from 0.50 to 0.95 in steps of 0.05 — a stricter and more informative metric than the older `mAP@0.5`.

### Practical Considerations

- **Confidence threshold** — detections below 0.25 (default) are suppressed. Lower it to catch more objects at the cost of more false positives; raise it to tighten results.
- **Input resolution** — YOLOv8 resizes input to 640×640 by default. Larger resolution catches small objects but increases inference time.
- **Fine-tuning** — for domain-specific classes or images far from COCO distribution (aerial, medical, industrial), fine-tuning on ~100–1000 labeled examples typically yields large gains.
- **Export** — Ultralytics supports exporting to ONNX, TensorRT, CoreML, and TFLite for deployment.
