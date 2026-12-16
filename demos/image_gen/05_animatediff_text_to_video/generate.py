#!/usr/bin/env python3
"""
Text-to-video with AnimateDiff-Lightning via HuggingFace diffusers.

Turns a text prompt into a short clip (16 frames, 512x512), fully locally, and
saves it as output.gif and output.mp4.

AnimateDiff takes a frozen *image* diffusion model (Stable Diffusion 1.5, here the
epiCRealism fine-tune) and inserts a "motion module": temporal attention layers
that let each pixel location attend across frames. The image model draws each
frame; the motion module keeps the frames consistent and moving together.
AnimateDiff-Lightning (ByteDance) is a distilled motion module that needs only
1-8 denoising steps instead of ~25.
"""

import argparse
import os
import sys
import time
import warnings

# Quiet library noise unrelated to the demo (optional torchvision backend, a
# diffusers rename of torch_dtype that older versions don't accept yet).
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("DIFFUSERS_VERBOSITY", "error")
os.environ.setdefault("HF_HUB_VERBOSITY", "error")
warnings.filterwarnings("ignore", message=".*torch_dtype.*")

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch

LIGHTNING_REPO = "ByteDance/AnimateDiff-Lightning"
BASE_REPO = "emilianJR/epiCRealism"   # SD1.5 fine-tune recommended by the Lightning authors
DOWNLOAD_SIZE = "~6 GB"
STEP_CHOICES = (1, 2, 4, 8)           # one distilled checkpoint per step count

DEFAULT_PROMPT = "a red fox walking through fresh snow in a pine forest, soft morning light"


def confirm_download(steps, assume_yes=False):
    """Ask before the first-time download; skip the question if the weights are cached."""
    from huggingface_hub import try_to_load_from_cache
    needed = [(LIGHTNING_REPO, f"animatediff_lightning_{steps}step_diffusers.safetensors")] + [
        (BASE_REPO, f) for f in ("unet/diffusion_pytorch_model.safetensors",
                                 "vae/diffusion_pytorch_model.safetensors",
                                 "text_encoder/model.safetensors")]
    if all(isinstance(try_to_load_from_cache(r, f), str) for r, f in needed) or assume_yes:
        return
    msg = (f"This demo downloads {BASE_REPO} and a {LIGHTNING_REPO} checkpoint "
           f"({DOWNLOAD_SIZE} in total) to the Hugging Face cache "
           f"(~/.cache/huggingface unless HF_HOME is set).")
    if not sys.stdin.isatty():
        sys.exit(msg + " Re-run with --yes to confirm.")
    if input(msg + " Continue? [y/N] ").strip().lower() not in ("y", "yes"):
        sys.exit("Download cancelled.")


def pick_device():
    """DEVICE env var > CUDA > Apple Silicon (MPS) > CPU."""
    if os.environ.get("DEVICE"):
        return os.environ["DEVICE"]
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def build_parser():
    p = argparse.ArgumentParser(description="Local text-to-video with AnimateDiff-Lightning")
    p.add_argument("prompt", nargs="?", default=DEFAULT_PROMPT,
                   help="Text prompt (default: a bundled sample prompt)")
    p.add_argument("-s", "--steps", type=int, choices=STEP_CHOICES, default=4,
                   help="Distilled checkpoint / denoising steps (default: 4)")
    p.add_argument("-f", "--frames", type=int, default=16,
                   help="Number of frames (default: 16, what the motion module was trained on)")
    p.add_argument("--fps", type=int, default=8, help="Playback frame rate (default: 8)")
    p.add_argument("-o", "--output", default="output",
                   help="Output path without extension; writes .gif and .mp4 (default: output)")
    p.add_argument("--seed", type=int, default=0, help="Random seed (default: 0)")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="Print modules, parameter counts, latent shapes per step, and timing")
    p.add_argument("-y", "--yes", action="store_true",
                   help="Skip the confirmation before a first-time model download")
    return p


def count_params(module):
    return sum(p.numel() for p in module.parameters()) / 1e6


def load_pipeline(steps, device, verbose):
    from diffusers import AnimateDiffPipeline, EulerDiscreteScheduler, MotionAdapter
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file

    # fp16 on GPUs; fp32 on CPU, where half precision is slow or unsupported.
    dtype = torch.float32 if device == "cpu" else torch.float16

    # 1. The motion module: temporal layers only, distilled for `steps` steps.
    ckpt = hf_hub_download(LIGHTNING_REPO, f"animatediff_lightning_{steps}step_diffusers.safetensors")
    adapter = MotionAdapter()
    adapter.load_state_dict(load_file(ckpt))

    # 2. The image model (SD1.5 UNet + CLIP text encoder + VAE). The pipeline
    #    builds a UNetMotionModel by interleaving the adapter's temporal blocks
    #    into the UNet's spatial blocks.
    pipe = AnimateDiffPipeline.from_pretrained(BASE_REPO, motion_adapter=adapter, torch_dtype=dtype)

    # 3. Lightning was distilled with this sampler setup; other schedulers degrade it.
    pipe.scheduler = EulerDiscreteScheduler.from_config(
        pipe.scheduler.config, timestep_spacing="trailing", beta_schedule="linear")
    pipe = pipe.to(device)

    if verbose:
        print(f"[verbose] base model:    {BASE_REPO}")
        print(f"[verbose] motion module: {os.path.basename(ckpt)}")
        print(f"[verbose] device: {device}, dtype: {dtype}")
        print(f"[verbose] params: motion adapter {count_params(adapter):.0f}M, "
              f"full UNetMotionModel {count_params(pipe.unet):.0f}M, "
              f"text encoder {count_params(pipe.text_encoder):.0f}M, VAE {count_params(pipe.vae):.0f}M")
    return pipe


def main():
    args = build_parser().parse_args()
    device = pick_device()

    confirm_download(args.steps, assume_yes=args.yes)
    print(f"Loading AnimateDiff-Lightning ({args.steps}-step) on {device} ...")
    pipe = load_pipeline(args.steps, device, args.verbose)

    def on_step_end(pipeline, step, timestep, callback_kwargs):
        # MPS queues work lazily; without a sync per step it queues every UNet pass
        # before running any, and the pending buffers exhaust memory.
        if device == "mps":
            torch.mps.synchronize()
        if args.verbose:
            lat = callback_kwargs["latents"]
            # Video latents are (batch, channels, frames, height/8, width/8).
            print(f"[verbose] step {step + 1}/{args.steps}  t={int(timestep)}  "
                  f"latents {tuple(lat.shape)}  std={lat.float().std():.3f}")
        return callback_kwargs

    if args.verbose:
        print(f"[verbose] prompt: {args.prompt!r}")
        print(f"[verbose] frames: {args.frames}, steps: {args.steps}, "
              f"guidance_scale: 1.0 (no CFG, distilled), seed: {args.seed}")

    t0 = time.time()
    result = pipe(
        prompt=args.prompt,
        num_frames=args.frames,
        num_inference_steps=args.steps,
        guidance_scale=1.0,
        generator=torch.Generator("cpu").manual_seed(args.seed),
        callback_on_step_end=on_step_end,
    )
    elapsed = time.time() - t0
    frames = result.frames[0]   # list of PIL images

    from diffusers.utils import export_to_gif, export_to_video
    gif, mp4 = f"{args.output}.gif", f"{args.output}.mp4"
    export_to_gif(frames, gif, fps=args.fps)
    export_to_video(frames, mp4, fps=args.fps)

    w, h = frames[0].size
    print(f"Generated {len(frames)} frames at {w}x{h} "
          f"({len(frames) / args.fps:.1f}s at {args.fps} fps) in {elapsed:.1f}s -> {gif}, {mp4}")
    if args.verbose:
        print(f"[verbose] {elapsed / args.steps:.2f}s per denoising step (all frames at once)")


if __name__ == "__main__":
    main()
