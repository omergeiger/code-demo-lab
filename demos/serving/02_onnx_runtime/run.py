"""ONNX Runtime optimized inference demo.

Takes a trained PyTorch model (ResNet18, ImageNet), exports it to the ONNX
interchange format, runs it with ONNX Runtime, quantizes it to int8, and
benchmarks all three against each other. The model is deliberately ordinary —
the subject of this demo is the *runtime layer underneath a model server*, not
the model.

The three things being compared:
  1. Native PyTorch (the training framework)        -- the baseline
  2. ONNX Runtime, FP32 (graph-optimized engine)    -- same math, faster engine
  3. ONNX Runtime, int8 (dynamic quantization)      -- smaller + faster on CPU

Everything is benchmarked on CPU so the comparison is apples-to-apples and so
int8 (a CPU-targeted optimization) is measured where it actually applies.
"""

import argparse
import logging
import os
import time
import urllib.request
import warnings

# Expected, noisy: legacy exporter notice + the quantizer's "pre-process" tip.
warnings.filterwarnings("ignore", category=DeprecationWarning, module="torch.onnx")
logging.getLogger().setLevel(logging.ERROR)

import numpy as np
import onnxruntime as ort
import torch
from PIL import Image
from torchvision.models import ResNet18_Weights, resnet18

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE_IMAGE = os.path.join(HERE, "sample.jpg")
SAMPLE_URL = "https://raw.githubusercontent.com/pytorch/hub/master/images/dog.jpg"
ONNX_FP32 = os.path.join(HERE, "resnet18.onnx")
ONNX_INT8 = os.path.join(HERE, "resnet18.int8.onnx")


def log(verbose, *args):
    if verbose:
        print(*args)


def ensure_sample_image():
    if not os.path.exists(SAMPLE_IMAGE):
        print(f"Downloading sample image -> {os.path.basename(SAMPLE_IMAGE)}")
        urllib.request.urlretrieve(SAMPLE_URL, SAMPLE_IMAGE)


def load_input(image_path, weights, verbose):
    """Preprocess an image into the (1, 3, 224, 224) tensor ResNet expects."""
    preprocess = weights.transforms()  # resize -> center-crop -> normalize
    img = Image.open(image_path).convert("RGB")
    tensor = preprocess(img).unsqueeze(0)  # add batch dim
    log(verbose, f"  input image:   {image_path} ({img.size[0]}x{img.size[1]})")
    log(verbose, f"  input tensor:  {tuple(tensor.shape)} {tensor.dtype}")
    return tensor


def export_onnx(model, example, verbose):
    """Trace the model and write an ONNX graph with a dynamic batch axis."""
    print("Exporting PyTorch -> ONNX (FP32)")
    torch.onnx.export(
        model,
        example,
        ONNX_FP32,
        input_names=["input"],
        output_names=["logits"],
        # batch dimension is variable so the same graph serves any batch size
        dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}},
        opset_version=17,
        # legacy TorchScript exporter: emits a graph the int8 quantizer's
        # shape inference handles cleanly (the dynamo exporter does not yet)
        dynamo=False,
    )
    log(verbose, f"  wrote {os.path.basename(ONNX_FP32)} "
                 f"({os.path.getsize(ONNX_FP32) / 1e6:.1f} MB)")


def quantize_int8(verbose):
    """Dynamic int8 quantization: weights -> int8, activations quantized on the fly."""
    from onnxruntime.quantization import QuantType, quantize_dynamic

    print("Quantizing ONNX FP32 -> int8 (dynamic)")
    quantize_dynamic(ONNX_FP32, ONNX_INT8, weight_type=QuantType.QInt8)
    log(verbose, f"  wrote {os.path.basename(ONNX_INT8)} "
                 f"({os.path.getsize(ONNX_INT8) / 1e6:.1f} MB)")


def make_session(path, verbose):
    sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    log(verbose, f"  session {os.path.basename(path)}: "
                 f"providers={sess.get_providers()}")
    return sess


def softmax_top5(logits, categories):
    probs = torch.softmax(torch.as_tensor(logits).flatten(), dim=0)
    top5 = torch.topk(probs, 5)
    return [(categories[i], probs[i].item()) for i in top5.indices.tolist()]


def benchmark(fn, runs, warmup=5):
    """Return (p50_ms, p99_ms) latency over `runs` timed calls."""
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    return float(np.percentile(times, 50)), float(np.percentile(times, 99))


def main():
    parser = argparse.ArgumentParser(description="ONNX Runtime optimized inference demo")
    parser.add_argument("image", nargs="?", default=None, help="path to an input image")
    parser.add_argument("--runs", type=int, default=50, help="timed runs per backend")
    parser.add_argument("-v", "--verbose", action="store_true", help="print internals")
    args = parser.parse_args()

    if args.image is None:
        ensure_sample_image()
        args.image = SAMPLE_IMAGE

    weights = ResNet18_Weights.DEFAULT
    categories = weights.meta["categories"]

    print("Loading ResNet18 (ImageNet, FP32) in PyTorch")
    model = resnet18(weights=weights).eval()
    n_params = sum(p.numel() for p in model.parameters())
    log(args.verbose, f"  params:        {n_params / 1e6:.1f}M")
    log(args.verbose, f"  ort version:   {ort.__version__}")
    log(args.verbose, f"  ort providers: {ort.get_available_providers()}")

    x = load_input(args.image, weights, args.verbose)
    x_np = x.numpy()

    # --- Build the three backends -------------------------------------------
    export_onnx(model, x, args.verbose)
    quantize_int8(args.verbose)
    sess_fp32 = make_session(ONNX_FP32, args.verbose)
    sess_int8 = make_session(ONNX_INT8, args.verbose)
    in_name = sess_fp32.get_inputs()[0].name

    def run_torch():
        with torch.no_grad():
            return model(x).numpy()

    def run_onnx_fp32():
        return sess_fp32.run(None, {in_name: x_np})[0]

    def run_onnx_int8():
        return sess_int8.run(None, {in_name: x_np})[0]

    # --- Correctness: ONNX outputs must match PyTorch -----------------------
    torch_logits = run_torch()
    fp32_logits = run_onnx_fp32()
    int8_logits = run_onnx_int8()
    fp32_diff = np.abs(torch_logits - fp32_logits).max()
    int8_diff = np.abs(torch_logits - int8_logits).max()

    print("\nCorrectness (max abs diff in logits vs PyTorch)")
    print(f"  ONNX FP32: {fp32_diff:.2e}   (should be ~1e-5, numerically identical)")
    print(f"  ONNX int8: {int8_diff:.2e}   (larger — quantization is lossy)")

    if args.verbose:
        print("\nTop-5 prediction per backend:")
        for name, logits in [("PyTorch  ", torch_logits),
                             ("ONNX FP32", fp32_logits),
                             ("ONNX int8", int8_logits)]:
            top = softmax_top5(logits, categories)
            print(f"  {name}: " + ", ".join(f"{lbl} {p:.2%}" for lbl, p in top[:3]))
    else:
        top1 = softmax_top5(torch_logits, categories)[0]
        print(f"\nTop-1 prediction: {top1[0]} ({top1[1]:.1%})")

    # --- Latency + size benchmark -------------------------------------------
    print(f"\nBenchmarking on CPU ({args.runs} runs, batch=1)...")
    backends = [
        ("PyTorch (CPU)", run_torch, None),
        ("ONNX FP32", run_onnx_fp32, ONNX_FP32),
        ("ONNX int8", run_onnx_int8, ONNX_INT8),
    ]
    print(f"\n  {'Backend':<16}{'p50 (ms)':>10}{'p99 (ms)':>10}{'size (MB)':>12}")
    print("  " + "-" * 48)
    baseline_p50 = None
    for name, fn, path in backends:
        p50, p99 = benchmark(fn, args.runs)
        if baseline_p50 is None:
            baseline_p50 = p50
        size = os.path.getsize(path) / 1e6 if path else 0.0
        size_str = f"{size:.1f}" if size else "-"
        speedup = f"  ({baseline_p50 / p50:.2f}x)" if path else ""
        print(f"  {name:<16}{p50:>10.2f}{p99:>10.2f}{size_str:>12}{speedup}")

    print("\nTakeaway: ONNX Runtime runs the *same* graph through an optimized engine,")
    print("typically beating the training framework's eager mode. int8 quantization")
    print("reliably shrinks the model ~4x; whether it's also faster is hardware-dependent")
    print("-- x86 with VNNI gains, but Apple Silicon's default int8 conv kernels often do")
    print("not. This is the runtime layer that sits *under* a model server.")


if __name__ == "__main__":
    main()
