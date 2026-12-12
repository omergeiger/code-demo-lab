# 01 - Text-to-Image with FLUX.1 schnell

Generate an image from a text prompt, entirely locally, using HuggingFace `diffusers`. No API key, no cloud - the model runs on your machine.

**Model:** `black-forest-labs/FLUX.1-schnell` (default) - Black Forest Labs' FLUX.1 [schnell], a ~12B-parameter rectified-flow transformer, **Apache-2.0 licensed** (free for any use, including commercial). Download ~24 GB at bf16. Also supported: `stabilityai/sdxl-turbo` (~7 GB) as a lighter/faster alternative via `--model sdxl-turbo`.
**Hardware:** Apple Silicon (Metal/MPS) or CUDA GPU; CPU works but is very slow. Tested target: M2 Max, 64 GB unified memory.

> **Image-OUT, not image-in.** These are *generative* (text → image) models - the opposite direction from vision/VLM models (image → text). Ollama does **not** run them; diffusion lives on the `diffusers`/`torch` stack. See the note in [`../../ai_providers/06_ollama_local_llm/README.md`](../../ai_providers/06_ollama_local_llm/README.md#multimodal-vision-models).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default: FLUX.1 schnell, bundled sample prompt, 4 steps -> output.png
python generate.py

# Your own prompt
python generate.py "a neon-lit cyberpunk alley in the rain, reflections, 35mm"

# Lighter/faster alternative model (1 step, ~7 GB)
python generate.py --model sdxl-turbo "a watercolor fox in a snowy forest"

# Control steps / seed / output path
python generate.py "a brass steampunk owl" --steps 6 --seed 42 --output owl.png

# Verbose: device, dtype, pipeline modules, sampling settings, timing
python generate.py --verbose
```

**First run:** downloads the model weights (FLUX schnell ~24 GB, one-time, cached under `~/.cache/huggingface`). The script asks before this download; pass `--yes` to skip the question. After that, loading takes a few seconds and a 4-step FLUX image takes roughly 20-60s on an M2 Max; SDXL-Turbo's single step is a few seconds.

---

## Model Background

### What a diffusion / flow model does

Text-to-image generators learn to turn **pure noise into an image** that matches a text prompt. Training corrupts real images with noise across many levels and teaches a neural network to reverse one step of that corruption. At inference you start from random noise and apply the network repeatedly ("denoising steps"), each step nudging the latent toward a clean image; a text encoder conditions every step so the result matches the prompt.

Modern systems are **latent** diffusion: the denoiser works in a compressed latent space (e.g. 64×64×16) produced by a **VAE**, not on raw pixels - far cheaper. A final VAE *decode* turns the clean latent into the output image.

The pipeline has three functional parts (visible in `--verbose`):
- **Text encoder(s)** - turn the prompt into conditioning embeddings. FLUX uses **two**: CLIP (short, global) + **T5-XXL** (long, detailed) - the reason FLUX follows complex prompts and renders legible text well.
- **Denoiser** - the large network that does the work. SDXL uses a **U-Net**; FLUX uses a **transformer** (DiT-style), hence the `transformer` module name.
- **VAE** - encodes/decodes between pixels and latents.

### FLUX's approach: rectified flow

FLUX is not classic DDPM diffusion - it's a **rectified-flow transformer**. Rectified flow trains the model to follow a (nearly) **straight-line path** from noise to data rather than the curved trajectory of standard diffusion. Straighter paths mean **far fewer steps** are needed for a good image, which is what makes the distilled `schnell` ("fast" in German) variant produce quality output in just 1-4 steps. Architecturally FLUX is a large **DiT** (diffusion transformer) operating on image latent tokens + text tokens jointly.

Because schnell is a **distilled, guidance-free** model, you run it with `guidance_scale=0` and a low step count - cranking steps or guidance up the way you would for a base SD model does not help and can hurt.

### Variants

| Variant | Params | Steps | License | Notes |
|---------|--------|-------|---------|-------|
| **FLUX.1 [schnell]** (default) | ~12B | 1-4 | **Apache-2.0** | Fastest, fully free incl. commercial. Best free local option. |
| FLUX.1 [dev] | ~12B | ~20-50 | Non-commercial | Higher fidelity, but personal/research use only. |
| FLUX.1 [pro] | - | - | API only | Closed, hosted - not a local download. |
| SDXL-Turbo (alt) | ~3.5B | 1 | Stability AI Community License (free for research, non-commercial, and commercial use under $1M annual revenue; registration required) | Much smaller/faster, lower prompt fidelity; good for quick tests. |

The default is **schnell** specifically because it is the rare combination of *high quality*, *fast*, and *truly free* (Apache-2.0). `dev` looks slightly better but its license blocks commercial use; for a learning/reference demo, schnell is the right pick.

### Why "free" - the license point

"Open weights" is not automatically "free to use". FLUX.1 **schnell** is **Apache-2.0**, which places essentially no restrictions on use, modification, or commercial deployment. FLUX.1 **dev** ships under a *non-commercial* license, SDXL base is under CreativeML OpenRAIL++-M (commercial allowed, with use-policy restrictions), while SDXL-Turbo has its own, stricter [Stability AI Community License](https://huggingface.co/stabilityai/sdxl-turbo/blob/main/LICENSE.md) (paid license above $1M annual revenue). Always check the variant, not just the family.

### Hardware sizing (Apple Silicon / unified memory)

Image models are smaller than large LLMs but still memory-hungry at load:

| Model | Weights (bf16/fp16) | Comfortable on |
|-------|---------------------|----------------|
| SDXL-Turbo | ~7 GB | 16 GB+ |
| FLUX.1 schnell | ~24 GB | 32 GB+ (comfortable on 64 GB) |

On a 64 GB M2 Max, FLUX schnell loads fully into unified memory and runs on the **MPS** backend. On smaller machines you can trade speed for memory with `pipe.enable_model_cpu_offload()` or load a **quantized GGUF** build of FLUX (the same quantization idea used by Ollama for LLMs) - not wired into this minimal demo, but the standard next step if you're memory-constrained.

### Key knobs

- **`num_inference_steps`** - more steps = (diminishing) quality at linear time cost. For schnell, 1-4 is the sweet spot; SDXL-Turbo uses 1.
- **`guidance_scale`** - strength of prompt adherence in classifier-free guidance. **Zero** for these distilled models; 5-9 is typical for *base* SD/SDXL (not used here).
- **`seed`** - fixes the initial noise for reproducible images.
- **Resolution** - left at each model's native default here (FLUX ~1024², SDXL-Turbo 512²). Off-native sizes degrade quality.

### Practical considerations

- **Prompt fidelity:** FLUX's dual text encoders (CLIP + T5) make it notably better at long, compositional prompts and rendered text than older SD models - lean into descriptive prompts.
- **No negative prompt on schnell:** guidance-free distilled models ignore negative prompts; structure the positive prompt instead.
- **First-run download dominates:** the ~24 GB pull is the slow part; subsequent runs are fast.
- **Editing/conditioning** (inpainting, ControlNet, img2img) are separate pipelines built on the same backbone - see the other proposed demos in this `image_gen` domain.
