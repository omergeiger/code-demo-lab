# 05 - Text-to-Video with AnimateDiff-Lightning

Generate a short video clip (16 frames, 512x512, 2 s at 8 fps) from a text prompt, entirely locally, using HuggingFace `diffusers`. Writes `output.gif` and `output.mp4`.

**Model:** [`ByteDance/AnimateDiff-Lightning`](https://huggingface.co/ByteDance/AnimateDiff-Lightning) motion module (453M params, distilled to 1/2/4/8 steps) on top of [`emilianJR/epiCRealism`](https://huggingface.co/emilianJR/epiCRealism), a photorealistic Stable Diffusion 1.5 fine-tune (860M-param UNet, CLIP ViT-L text encoder, SD VAE). Both are CreativeML OpenRAIL-M. Download ~6 GB.
**Hardware:** CUDA, then Apple Silicon (MPS), then CPU; `DEVICE=cpu|cuda|mps` overrides. fp16 on GPU, fp32 on CPU (very slow). Tested on an M2 Max, 64 GB.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Default prompt (a fox walking through snow), 4-step checkpoint -> output.gif, output.mp4
python generate.py

# Your own prompt
python generate.py "waves crashing on a rocky coast at sunset, drone shot"

# Fewer steps = faster, rougher (each step count is its own ~0.9 GB checkpoint)
python generate.py --steps 2

# Frames, playback rate, seed, output name
python generate.py --frames 16 --fps 8 --seed 42 --output fox

# Verbose: modules, parameter counts, latent shape and noise level per step, timing
python generate.py --verbose
```

**First run:** downloads ~6 GB to `~/.cache/huggingface` (asks first; `--yes` skips the question). On an M2 Max a 16-frame clip takes about 2.5 minutes (~35 s per step, since each step denoises all 16 frames together). A CUDA GPU should be much faster (not tested here).

---

## Model Background

### The problem

Text-to-video means generating frames that each look right *and* agree with each other over time: same subject, same lighting, plausible motion. Image models alone can't do this. Run one 16 times with the same prompt and you get 16 unrelated pictures. Video models fall into two families:

| Approach | Examples | How it works |
|---|---|---|
| **Inflate an image model** | AnimateDiff, ModelScope T2V, early Stable Video Diffusion | Take a pretrained image UNet, add temporal layers, train only those on video |
| **Native video transformer (DiT)** | Sora, Veo, LTX-Video, Wan 2.x, HunyuanVideo, CogVideoX | Patchify a compressed spatio-temporal latent and run full 3D attention; trained on video from the start |

AnimateDiff is the clearest example of the first family. It is small, fast and runs on a laptop, and it shows the core idea: video = image model + temporal layers. Native DiTs give clearly better motion and coherence over longer clips, but need 10-20+ GB of weights and much more compute.

### Architecture: the motion module

AnimateDiff ([Guo et al., 2023](https://arxiv.org/abs/2307.04725)) keeps a Stable Diffusion 1.5 UNet **frozen** and inserts a **motion module** after each spatial block:

- The latent for a clip is a 5D tensor `(batch, 4 channels, frames, H/8, W/8)`, here `(1, 4, 16, 64, 64)`.
- **Spatial layers** (the original SD UNet) fold frames into the batch and process each frame as an independent image: `(B*F, C, H, W)`.
- **Temporal layers** (the motion module) fold the spatial positions into the batch instead and run self-attention **along the frame axis**: `(B*H*W, F, C)`. Each pixel location attends to the same location in the other 15 frames, with sinusoidal position encodings for frame order.
- The motion module's output projections start at zero, so at the start of training the inflated model behaves exactly like the image model. Training on video (WebVid-10M) then teaches only motion.

`--verbose` shows the split: 453M motion-adapter params out of 1313M in the combined `UNetMotionModel`.

Because the motion module is separate from the image weights, it plugs into **any SD1.5 fine-tune**. Swapping `BASE_REPO` for an anime, painterly or photoreal checkpoint changes the look while keeping the motion. That separation is AnimateDiff's main practical advantage.

### Lightning: few-step distillation

The original AnimateDiff needs ~25 steps with classifier-free guidance (CFG), so 50 UNet passes over all frames. **AnimateDiff-Lightning** ([Lin & Yang, 2024](https://arxiv.org/abs/2403.12706)) uses *progressive adversarial diffusion distillation*. A student learns to cover several teacher steps in one, with a discriminator keeping the output sharp. The result is checkpoints for 1, 2, 4 and 8 steps, and no CFG (`guidance_scale=1.0`), so one UNet pass per step instead of two.

| Checkpoint | UNet passes | Quality |
|---|---|---|
| 1-step | 1 | Experimental; blurry |
| 2-step | 2 | Usable, softer detail |
| **4-step** (default) | 4 | Good balance |
| 8-step | 8 | Best; closest to the 25-step teacher |

The distilled checkpoints expect the sampler they were trained with: Euler, `timestep_spacing="trailing"`, `beta_schedule="linear"`. Other schedulers degrade output noticeably.

### Training data

- **Base image model:** SD1.5 trained on LAION-5B subsets (512x512); epiCRealism fine-tunes it toward photorealism.
- **Motion module:** WebVid-10M, ~10M stock-footage clips with captions. Stock footage explains the strengths (slow camera pans, nature, people walking) and the gaps: fast or complex action, hands and object interactions are weak, and some outputs drift toward stock-video framing.
- Lightning distilled from AnimateDiff v2 across several base models, so it works on many SD1.5 checkpoints, not just the one used here.

### Reading the output

- **Clip length is fixed by training:** the motion module saw 16-frame windows. Asking for many more frames reduces coherence; longer videos in practice use sliding windows (`FreeNoise`, context scheduling) or a native video model.
- **Motion is mostly local:** temporal attention is per pixel location, so the model is good at swaying, flowing and small subject moves, and weaker at large displacement or scene changes.
- **The `std` column in `--verbose`** is the latent's spread after each step. It falls from ~6.5 to ~0.8 as noise is removed; ~0.8 is the typical spread of a clean SD latent.
- **Seeds matter more than in images:** one seed fixes the noise for all 16 frames, so `--seed` changes both the composition and the motion.

### Practical considerations

- **Speed and memory:** all frames are denoised together, so compute and attention memory grow with frames x resolution. On Apple Silicon the script syncs MPS after every step: without that, MPS queues several UNet passes and runs out of memory.
- **Controllability:** the AnimateDiff ecosystem adds *Motion LoRAs* (camera pan, zoom, tilt), ControlNet per frame (pose, depth), and image-to-video via IP-Adapter or SparseCtrl. All of these are available in `diffusers`.
- **When to move on:** for longer clips (5 s and up), higher resolution or complex motion, use a native video DiT such as LTX-Video or Wan 2.1 (both have `diffusers` pipelines). Expect several times the download and minutes per clip on a laptop.
- **Fine-tuning:** train a Motion LoRA on a handful of clips to teach a specific camera move; restyle by swapping the SD1.5 base rather than retraining the motion module.
