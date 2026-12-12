#!/usr/bin/env python3
"""
Text-to-image generation with FLUX.1 [schnell] via HuggingFace diffusers.

Turns a text prompt into a PNG, fully locally. Default model is FLUX.1 [schnell]
(Apache-2.0, the best free local text-to-image model). SDXL-Turbo is supported as a
lighter/faster alternative via --model sdxl-turbo.

These are image-OUT models (text in -> image out) - the opposite direction from the
vision/VLM models, which are image-IN (image -> text). Ollama does not run these at
all; diffusion lives on the diffusers/torch stack.
"""

import argparse
import os
import sys
import time

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch

# Model registry: each entry knows its repo, pipeline class, and the sampling
# settings that variant expects. FLUX.1 schnell and SDXL-Turbo are both *distilled*
# few-step models, so both run with guidance disabled (guidance_scale=0).
MODELS = {
    "flux-schnell": {
        "repo": "black-forest-labs/FLUX.1-schnell",
        "pipeline": "FluxPipeline",
        "steps": 4,            # schnell is distilled to ~1-4 steps
        "guidance": 0.0,       # no classifier-free guidance needed
        "dtype": torch.bfloat16,
        "size": "~24 GB",
    },
    "sdxl-turbo": {
        "repo": "stabilityai/sdxl-turbo",
        "pipeline": "AutoPipelineForText2Image",
        "steps": 1,            # turbo is a 1-step model
        "guidance": 0.0,
        "dtype": torch.float16,
        "size": "~7 GB",
    },
}

DEFAULT_PROMPT = (
    "a serene Japanese garden with a koi pond at golden hour, "
    "cinematic lighting, highly detailed, soft mist"
)


def confirm_download(repo, size, assume_yes=False, revision=None):
    """Ask before a large first-time download; skip the question if the weights are cached."""
    from huggingface_hub import snapshot_download
    try:
        snapshot_download(repo, revision=revision, local_files_only=True)
        return  # already cached, nothing to download
    except Exception:
        pass
    if assume_yes:
        return
    msg = (f"This demo downloads {repo} ({size}) to the Hugging Face cache "
           f"(~/.cache/huggingface unless HF_HOME is set).")
    if not sys.stdin.isatty():
        sys.exit(msg + " Re-run with --yes to confirm.")
    if input(msg + " Continue? [y/N] ").strip().lower() not in ("y", "yes"):
        sys.exit("Download cancelled.")


def pick_device():
    """DEVICE env var (e.g. from the root .env) > CUDA > Apple Silicon (MPS) > CPU."""
    if os.environ.get("DEVICE"):
        return os.environ["DEVICE"]
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def build_parser():
    p = argparse.ArgumentParser(description="Local text-to-image with FLUX.1 schnell / SDXL-Turbo")
    p.add_argument("prompt", nargs="?", default=DEFAULT_PROMPT,
                   help="Text prompt (default: a bundled sample prompt)")
    p.add_argument("-m", "--model", choices=list(MODELS), default="flux-schnell",
                   help="Model to use (default: flux-schnell)")
    p.add_argument("-s", "--steps", type=int, default=None,
                   help="Denoising steps (default: model-specific - 4 for flux, 1 for turbo)")
    p.add_argument("-o", "--output", default="output.png",
                   help="Output PNG path (default: output.png)")
    p.add_argument("--seed", type=int, default=0,
                   help="Random seed for reproducibility (default: 0)")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="Print device, dtype, sampling settings, latent shape, and timing")
    p.add_argument("-y", "--yes", action="store_true",
                   help="Skip the confirmation before a first-time model download")
    return p


def load_pipeline(model_key, device, verbose):
    """Import the right pipeline class lazily and load the weights onto `device`."""
    cfg = MODELS[model_key]

    if cfg["pipeline"] == "FluxPipeline":
        from diffusers import FluxPipeline
        pipe = FluxPipeline.from_pretrained(cfg["repo"], torch_dtype=cfg["dtype"])
    else:
        from diffusers import AutoPipelineForText2Image
        pipe = AutoPipelineForText2Image.from_pretrained(cfg["repo"], torch_dtype=cfg["dtype"])

    pipe = pipe.to(device)

    if verbose:
        print(f"[verbose] repo:    {cfg['repo']}  ({cfg['size']} download)")
        print(f"[verbose] device:  {device}")
        print(f"[verbose] dtype:   {cfg['dtype']}")
        # Components are shared across diffusion pipelines: text encoder(s) -> tokenizer
        # -> transformer/unet denoiser -> VAE decoder.
        comps = [n for n in ("text_encoder", "text_encoder_2", "transformer", "unet", "vae")
                 if getattr(pipe, n, None) is not None]
        print(f"[verbose] modules: {', '.join(comps)}")
    return pipe


def main():
    args = build_parser().parse_args()
    cfg = MODELS[args.model]
    steps = args.steps if args.steps is not None else cfg["steps"]
    device = pick_device()

    confirm_download(cfg["repo"], cfg["size"], assume_yes=args.yes)
    print(f"Loading {args.model} ({cfg['repo']}) on {device} ...")
    pipe = load_pipeline(args.model, device, args.verbose)

    generator = torch.Generator(device="cpu").manual_seed(args.seed)

    if args.verbose:
        print(f"[verbose] prompt:  {args.prompt!r}")
        print(f"[verbose] steps:   {steps}, guidance_scale: {cfg['guidance']}, seed: {args.seed}")

    t0 = time.time()
    result = pipe(
        prompt=args.prompt,
        num_inference_steps=steps,
        guidance_scale=cfg["guidance"],
        generator=generator,
    )
    elapsed = time.time() - t0

    image = result.images[0]
    image.save(args.output)

    print(f"Generated {image.width}x{image.height} image in {elapsed:.1f}s -> {args.output}")
    if args.verbose:
        print(f"[verbose] {elapsed / steps:.2f}s per denoising step")


if __name__ == "__main__":
    main()
