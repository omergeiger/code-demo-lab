# ML Serving — Demo Plan

This section treats **model serving as a discipline in its own right**: how you take a trained model — a scikit-learn classifier, a vision net, an LLM — and put it behind an endpoint that other systems can call, reliably and fast.

Training answers *"can the model learn the task?"* Serving answers everything that comes after: *How do I expose it over the network? How do I keep latency low under concurrent load? How do I get more throughput out of the same hardware? How do I version, monitor, and roll it back?* These are different skills with their own tools, and most ML engineers spend more career-time here than on training.

> **Relationship to the `agents` section.** Demo `agents/13` (in-process `transformers`) and `ai_providers/06` (Ollama) already cover LLM inference *backends* as a means to drive an agent; vLLM and other backends are planned. This section is about serving *as the subject itself* — generic to any model type, with production concerns (schemas, batching, optimized runtimes, scaling, benchmarking) front and center. The two complement each other; where they touch, this section links across rather than repeating.

---

## The Serving Landscape

There is no single "model server." The right tool depends on model type, traffic shape, and hardware. The landscape splits into five layers:

| Layer | What it does | Representative tools |
|-------|--------------|----------------------|
| **1. Web framework (DIY baseline)** | Wrap a model in a hand-written HTTP endpoint. Maximum control, zero serving features for free. | FastAPI, Flask, Litestar |
| **2. Optimized runtimes** | Convert the model to a portable, hardware-accelerated graph that runs faster than the training framework. | ONNX Runtime, TorchScript, OpenVINO, TensorRT, CoreML |
| **3. Purpose-built model servers** | Frameworks that add batching, versioning, multi-model hosting, metrics, and packaging on top of your model. | BentoML, Ray Serve, TorchServe, NVIDIA Triton, KServe |
| **4. LLM-specialized servers** | High-throughput token generation: continuous batching, paged KV cache, tensor parallelism. | vLLM, TGI, SGLang, LightLLM, llama.cpp |
| **5. Cross-cutting concerns** | Patterns that apply at every layer. | Dynamic batching, quantization, streaming (SSE), autoscaling/replicas, p50/p99 latency, observability |

The progression below is **deliberately bottom-up**: start with the raw baseline so every higher-level feature has something concrete to contrast against.

---

## Demos

| # | Name | Stack | What it shows | Runs on Apple Silicon? |
|---|------|-------|---------------|------------------------|
| 01 | [FastAPI Model Server](#01-fastapi-model-server) | FastAPI + Pydantic + uvicorn | The from-scratch baseline every framework abstracts: a model behind a typed `/predict` endpoint with validation and health checks | ✅ Yes |
| 02 | [ONNX Runtime Optimized Inference](#02-onnx-runtime-optimized-inference) | PyTorch → ONNX → onnxruntime | Export once, run anywhere; graph optimization + int8 quantization; latency benchmark vs native PyTorch | ✅ Yes (✅ **Done**) |
| 03 | [Dynamic Batching with BentoML](#03-dynamic-batching-with-bentoml) | BentoML | Server-side adaptive batching: throughput under concurrent load vs one-request-at-a-time — the single highest-leverage serving optimization | ✅ Yes |
| 04 | [Scaling & Replicas with Ray Serve](#04-scaling--replicas-with-ray-serve) | Ray Serve | Horizontal scaling: multiple model replicas, request routing, and a multi-stage inference graph (preprocess → model → postprocess) | ✅ Yes |
| 05 | [LLM Serving Throughput Benchmark](#05-llm-serving-throughput-benchmark) | vLLM (or TGI) + load generator | Why LLM serving needs its own stack: continuous batching + paged KV cache; plot tokens/sec vs concurrency against a naive baseline | ⚠️ CUDA-first (see notes) |

02 is done; 01, 03, 04 and 05 are proposed. Recommended build order is 01 → 05.

---

## Demo Specs

### 01: FastAPI Model Server

**Stack:** FastAPI + Pydantic + uvicorn
**Status:** Proposed

**What it shows:**
The baseline that every serving framework exists to improve on. You write the HTTP layer by hand: a `/predict` POST endpoint, a Pydantic request/response schema for input validation and typed output, a `/health` check, and model-load-once-at-startup (not per request). Running this first makes the value of layers 2–4 concrete — you feel the absence of batching, metrics, and versioning, so you understand exactly what the later frameworks are giving you.

**Serves:** A small scikit-learn classifier (e.g. Iris or a digits SVM) — trained inline or loaded from a pickle, so the focus stays on the serving layer, not the model.

**Concepts demonstrated:**
- Load the model once at app startup (`lifespan` / startup event), not on every request
- Typed request/response with Pydantic — automatic 422 on bad input
- `/predict` and `/health` endpoints; auto-generated OpenAPI docs at `/docs`
- A `curl` and a Python `requests` client script

**Output:** A running server; example requests with JSON predictions printed; the interactive Swagger UI.

---

### 02: ONNX Runtime Optimized Inference

**Stack:** PyTorch → ONNX export → onnxruntime
**Status:** Proposed

**What it shows:**
The "convert once, run fast, run anywhere" pattern. Take a trained PyTorch model, export it to the ONNX interchange format, and run inference with ONNX Runtime — a framework-agnostic engine with graph-level optimizations (operator fusion, constant folding) and optional int8 quantization. The demo benchmarks the same inputs through native PyTorch vs ONNX Runtime and reports the latency delta. This is the layer that sits *underneath* a model server when you care about per-request speed.

**Concepts demonstrated:**
- `torch.onnx.export` with dynamic axes for variable batch size
- Load and run with `onnxruntime.InferenceSession`; verify outputs match PyTorch within tolerance
- Dynamic (int8) quantization with `onnxruntime.quantization`
- Latency benchmark: native PyTorch vs ONNX FP32 vs ONNX int8 (p50/p99 over N runs)
- Execution providers: CPU vs CoreML (Apple) vs CUDA — picked at runtime

**Output:** A correctness check (max abs diff vs PyTorch) and a latency/size comparison table.

---

### 03: Dynamic Batching with BentoML

**Stack:** BentoML
**Status:** Proposed

**What it shows:**
The single most important throughput optimization in serving, and the first one you'd never want to write by hand. Under concurrent load, **server-side adaptive batching** collects individual incoming requests within a small time window, runs them through the model as one batch, and scatters the results back — turning N expensive forward passes into one. BentoML provides this declaratively. The demo fires concurrent load at the server with batching off vs on and shows the throughput gain (and the latency trade-off).

**Concepts demonstrated:**
- Define a BentoML `Service` wrapping a model runner
- Enable adaptive batching (`max_batch_size`, `max_latency_ms`) with one config change
- A load generator that fires K concurrent requests
- Measure requests/sec and p99 latency: batching off vs on
- The fundamental trade-off: batching raises throughput but adds queueing latency

**Output:** A throughput/latency table contrasting batched vs unbatched under identical load.

---

### 04: Scaling & Replicas with Ray Serve

**Stack:** Ray Serve
**Status:** Proposed

**What it shows:**
Going from one process to many. Ray Serve runs multiple **replicas** of a model behind a single endpoint and load-balances across them, and lets you compose a **multi-stage inference graph** — e.g. a preprocessing deployment feeding a model deployment feeding a postprocessing deployment, each scaled independently. This is the abstraction for "my single instance is saturated" and "my pipeline has stages with different costs."

**Concepts demonstrated:**
- A `@serve.deployment` with `num_replicas` > 1; observe round-robin routing
- Compose deployments into a graph (deployment handles calling other deployments)
- Independent scaling: more replicas for the expensive stage only
- Where this maps onto production autoscaling (KServe / Ray on Kubernetes) — discussed, not deployed

**Output:** Logs showing requests fanning out across replicas; an end-to-end pipeline response.

---

### 05: LLM Serving Throughput Benchmark

**Stack:** vLLM (primary) or TGI; a concurrent load generator
**Status:** Proposed

**What it shows:**
Why LLMs broke the generic model-server mold and spawned their own serving stack. Two innovations do the heavy lifting: **continuous (in-flight) batching** — new requests join the running batch at the next token step instead of waiting for the batch to drain — and **PagedAttention**, which manages the KV cache like virtual memory so GPU memory isn't wasted on padding. The demo drives concurrent generation requests and plots tokens/sec and p99 latency as concurrency rises, against a naive "one request at a time" baseline (the in-process loop from `agents/13`).

**Concepts demonstrated:**
- Launch vLLM's OpenAI-compatible server for a small model (e.g. Qwen2.5-0.5B/1.5B)
- A load generator issuing K concurrent completions
- Throughput vs concurrency curve: where continuous batching pulls ahead
- KV cache / PagedAttention explained at the level of *why* it matters for memory

> **Hardware note.** vLLM and TGI are CUDA-first; their Apple Silicon support is CPU-only and slow, and TGI is Docker/GPU-oriented. On a Mac this demo is best run against a remote GPU (Colab/cloud) or with the benchmark scaled down for illustration. The *concepts* (continuous batching, paged KV cache) are the takeaway regardless of where it runs — consider an `llama.cpp`-server variant as a local-friendly alternative if a CUDA box isn't available.

---

## Setup

Serving frameworks have heavier and more conflicting dependencies than typical demos (uvicorn vs ray vs bentoml vs vllm), so **each demo gets its own `.venv` and `requirements.txt`** rather than one shared environment.

```bash
cd demos/serving/02_onnx_runtime   # or any other demo folder
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Server demos run in two terminals — one for the server, one for the client/load generator. Each demo's README documents both commands.

---

## Design Principles

- **Bottom-up.** Start from the hand-written FastAPI baseline so every framework feature (batching, replicas, optimized runtime) is felt as the solution to a concrete pain, not introduced in a vacuum.
- **Serving, not modeling.** Models are deliberately small and boring (Iris, a tiny CNN, a 0.5B LLM). The interesting part is the layer around the model, not the model.
- **Measure it.** Serving claims ("batching is faster") are only worth anything with numbers. Demos that optimize must benchmark — throughput and p50/p99 latency, before vs after.
- **One concern per demo.** Each demo isolates one serving idea (a baseline, an optimized runtime, batching, scaling, LLM-specific throughput) so the contribution of each is unambiguous.
- **Honest about hardware.** Where a tool is CUDA-first (Triton, TGI, vLLM at scale), the README says so and offers a Mac-runnable path or a "concepts-only" framing rather than pretending it runs everywhere.
- **Per-demo environments.** Serving dependency stacks conflict; isolation keeps each demo reproducible.
