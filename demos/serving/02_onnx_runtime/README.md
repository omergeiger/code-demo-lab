# 02 — ONNX Runtime Optimized Inference

Exports a trained PyTorch model (ResNet18, ImageNet) to the ONNX interchange format, runs it with ONNX Runtime, quantizes it to int8, and benchmarks all three backends against each other. The model is deliberately ordinary — the subject of this demo is the **runtime layer that sits underneath a model server**, not the model.

**Model:** ResNet18 (~11.7M params, ImageNet-1k, FP32 ~47 MB)
**Library:** PyTorch → `torch.onnx` export → `onnxruntime`
**Hardware:** Benchmarked on CPU (so the comparison is apples-to-apples and int8 is measured where it applies)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default: downloads a sample image, exports, quantizes, benchmarks
python run.py

# Your own image
python run.py path/to/image.jpg

# Show internals: shapes, providers, file sizes, top-5 per backend
python run.py --verbose

# More timed runs for a stabler benchmark
python run.py --runs 100
```

## What to expect

On first run, ResNet18 weights (~45 MB) download to the Torch hub cache and a sample image is fetched. The script writes two artifacts to the demo directory — `resnet18.onnx` (FP32) and `resnet18.int8.onnx` (int8) — then prints a correctness check and a latency/size table. The whole run takes a few seconds after the one-time download.

Typical output on Apple Silicon (M-series, CPU):

```
Correctness (max abs diff in logits vs PyTorch)
  ONNX FP32: 7.63e-06   (numerically identical)
  ONNX int8: 1.52e+00   (larger — quantization is lossy)

Top-1 prediction: Samoyed (88.5%)

  Backend           p50 (ms)  p99 (ms)   size (MB)
  ------------------------------------------------
  PyTorch (CPU)        12.66     16.10           -
  ONNX FP32            11.25     15.07        46.7  (1.13x)
  ONNX int8            28.69     35.81        11.7  (0.44x)
```

Two honest results worth noticing:
- **ONNX FP32 matches PyTorch** to ~1e-6 (same math, optimized engine) and is modestly faster.
- **int8 is 4x smaller but slower here.** That is real and hardware-specific: int8 conv speedups depend on instructions the default ONNX Runtime build uses on x86 (VNNI). Apple Silicon's ARM int8 conv kernels often don't beat FP32. The size win is reliable; the speed win is not portable. This is exactly the kind of thing you only learn by measuring.

---

## Model Background

### What problem this layer solves

A model trained in PyTorch (or TensorFlow, JAX…) carries its whole training framework with it at inference time — eager-mode Python dispatch, autograd machinery, framework-specific kernels. That's fine for research but heavy for serving. The **optimized runtime layer** decouples *what the model computes* from *what executes it*: you convert the trained graph to a portable format once, then run it through an inference-only engine that applies graph-level optimizations and targets the deployment hardware. This is the layer that sits beneath a model server (demos 01, 03, 04) — orthogonal to batching and scaling, and stackable with them.

### ONNX — the interchange format

**ONNX** (Open Neural Network Exchange) is a framework-neutral specification for a computation graph: a list of operators (Conv, Gemm, Relu, …) with versioned semantics (the *opset*), plus the weights as initializers. Exporting to ONNX means tracing the model's forward pass into this static graph.

- **`torch.onnx.export`** records the operations executed on an example input and serializes them. PyTorch 2.9+ defaults to a new `torch.export`/dynamo-based exporter; this demo passes `dynamo=False` to use the legacy TorchScript exporter, which currently emits a graph the int8 quantizer's shape inference handles cleanly.
- **Dynamic axes** mark dimensions that vary at runtime. Here the batch dimension is dynamic (`{0: "batch"}`) so one exported graph serves any batch size — essential for a server that batches requests.
- **Opset version** pins operator semantics. Newer opsets add ops and fix edge cases; the runtime must support the opset you export.

### ONNX Runtime — the engine

**ONNX Runtime** (Microsoft) executes ONNX graphs. On load it applies optimizations — constant folding, operator fusion (e.g. Conv+BN+Relu into one kernel), redundant-node elimination — then dispatches to an **execution provider** (EP):

| EP | Hardware |
|----|----------|
| `CPUExecutionProvider` | Any CPU (default) |
| `CoreMLExecutionProvider` | Apple Neural Engine / GPU |
| `CUDAExecutionProvider` / `TensorrtExecutionProvider` | NVIDIA GPU |
| `OpenVINOExecutionProvider` | Intel CPU/iGPU/VPU |

The same `.onnx` file runs on all of them — you pick the EP at session creation. This demo pins `CPUExecutionProvider` for a fair, reproducible benchmark.

### Quantization

**Quantization** stores weights (and optionally activations) in lower precision to shrink the model and, on supported hardware, speed it up. This demo uses **dynamic int8 quantization** (`quantize_dynamic`): weights are converted to int8 at export time, and activations are quantized on the fly per inference. It needs no calibration dataset, which makes it the easiest quantization to apply.

| Mode | Weights | Activations | Needs calibration data? |
|------|---------|-------------|--------------------------|
| Dynamic (this demo) | int8 | quantized at runtime | No |
| Static | int8 | int8 (precomputed scales) | Yes (a calibration set) |
| Float16 | fp16 | fp16 | No (GPU-oriented) |

The cost is accuracy: int8 logits differ visibly from FP32 (the demo's correctness check shows ~1.5 max abs diff vs ~1e-6 for FP32), though the top-1 prediction usually survives. The benefit is a ~4x smaller file; the latency benefit is **hardware-dependent** — strong on x86 with VNNI, often absent on Apple Silicon for conv-heavy nets. Static quantization generally serves inference faster than dynamic but requires a representative calibration set.

### Key concepts to interpret the results

- **Max abs diff** quantifies how far a backend's logits drift from the PyTorch reference. ~1e-6 means numerically identical (FP32 ONNX); large values mean lossy (int8).
- **p50 / p99 latency** — median and tail latency over many runs. Tail (p99) matters for serving SLAs; a backend with good p50 but bad p99 stalls under load.
- **Warmup** — the first few inferences pay one-time costs (graph optimization, memory allocation, cache warming). The benchmark discards warmup runs so steady-state latency is measured.

### Practical considerations

- **When ONNX is worth it:** cross-framework deployment, running where PyTorch is heavyweight (edge, serverless), or to unlock a hardware-specific EP (TensorRT, OpenVINO, CoreML).
- **When to quantize:** memory- or bandwidth-bound deployments, or x86 targets with VNNI where int8 also speeds up. Always *measure* on the target hardware before assuming a speedup — as this demo shows, the size win and the speed win are separate questions.
- **Beyond this demo:** static (calibrated) quantization for better int8 latency; per-channel quantization for accuracy; running the GPU EPs; and `onnxruntime`'s own server bindings for production serving.
