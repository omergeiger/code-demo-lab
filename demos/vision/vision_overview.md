# Computer Vision Topics Overview

Reference for the models, libraries, and toolkits covered by demos in this repo.

## Foundational Libraries

| Library | Use Case |
|---|---|
| **OpenCV** | Classical CV — filtering, edge detection, optical flow, camera calibration |
| **Pillow (PIL)** | Image I/O and basic transforms |
| **scikit-image** | Scientific image processing, morphology, segmentation |
| **albumentations** | Fast, rich augmentation pipelines for training |

## Deep Learning Frameworks

- **PyTorch** — dominant research/production framework; `torchvision` has pretrained models + datasets
- **TensorFlow/Keras** — still widely deployed, especially in mobile/edge (TFLite)
- **JAX/Flax** — growing adoption in research (Google)

## Key Model Families

**Classification**
- ResNet, EfficientNet, ConvNeXt (CNN-based)
- ViT, DeiT, Swin Transformer (Vision Transformers — now dominant at scale)

**Detection**
- YOLO family (v8/v9/v10/11 via Ultralytics) — fast, easy to use
- DETR / RT-DETR — transformer-based, cleaner architecture
- Detectron2 (Meta) — research-grade Faster R-CNN / Mask R-CNN

**Segmentation**
- SAM / SAM 2 (Meta) — promptable segmentation, strong zero-shot
- Mask2Former — panoptic/instance/semantic unified
- SegFormer — efficient semantic segmentation

**Depth / 3D**
- Depth Anything v2 — monocular depth estimation
- DUSt3R / MASt3R — 3D reconstruction from images

**Vision-Language (VLMs)**
- CLIP / SigLIP — image-text embeddings, zero-shot classification
- Florence-2 — unified vision tasks (detection, captioning, grounding)
- LLaVA, InternVL, Qwen-VL — multimodal LLMs with strong vision

## High-Level Toolkits

- **Ultralytics** — YOLO models, easiest path to training/inference
- **Hugging Face `transformers`** — unified API for most modern models (ViT, DETR, SAM, CLIP, etc.)
- **timm (PyTorch Image Models)** — 1000+ pretrained classification backbones
- **MMDetection / MMSegmentation** — OpenMMLab suite, strong for research configs

## Practical Guidance

- **Quick prototyping:** Ultralytics (detection/segmentation) or HuggingFace pipeline
- **Custom training:** timm backbone + your head, or fine-tune via HuggingFace `Trainer`
- **Zero-shot tasks:** SAM for segmentation, CLIP for classification, Florence-2 for grounding
- **Edge/mobile:** YOLO-nano, EfficientDet, or export to ONNX/TFLite
