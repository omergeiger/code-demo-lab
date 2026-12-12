import argparse
import os
import urllib.request
from pathlib import Path

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import matplotlib
matplotlib.use("Agg")
import matplotlib.cm as cm
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation

SAMPLE_URL = "https://ultralytics.com/images/bus.jpg"
SAMPLE_PATH = Path(__file__).parent / "sample.jpg"
OUTPUT_PATH = Path(__file__).parent / "output.jpg"
MODEL_ID = "depth-anything/Depth-Anything-V2-Small-hf"


def ensure_sample():
    if not SAMPLE_PATH.exists():
        print("Downloading sample image...")
        urllib.request.urlretrieve(SAMPLE_URL, SAMPLE_PATH)


def colorize_depth(depth_np):
    d_min, d_max = depth_np.min(), depth_np.max()
    normalized = (depth_np - d_min) / (d_max - d_min + 1e-8)
    colored = (cm.plasma(normalized)[:, :, :3] * 255).astype(np.uint8)
    return Image.fromarray(colored)


def main():
    parser = argparse.ArgumentParser(description="Depth Anything v2 monocular depth estimation demo")
    parser.add_argument("image", nargs="?", default=str(SAMPLE_PATH), help="Path to input image")
    args = parser.parse_args()

    ensure_sample()

    device = os.environ.get("DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Using device: {device}")
    print(f"Loading {MODEL_ID} ...")
    processor = AutoImageProcessor.from_pretrained(MODEL_ID)
    model = AutoModelForDepthEstimation.from_pretrained(MODEL_ID).to(device)
    model.eval()

    image = Image.open(args.image).convert("RGB")
    inputs = processor(images=image, return_tensors="pt").to(device)

    print("Running inference...")
    with torch.no_grad():
        depth = model(**inputs).predicted_depth  # (1, H', W')

    depth = torch.nn.functional.interpolate(
        depth.unsqueeze(1),
        size=(image.height, image.width),
        mode="bicubic",
        align_corners=False,
    ).squeeze().cpu().numpy()

    print(f"Depth range: {depth.min():.3f} – {depth.max():.3f} (relative units)")

    depth_img = colorize_depth(depth)
    combined = Image.new("RGB", (image.width * 2, image.height))
    combined.paste(image, (0, 0))
    combined.paste(depth_img, (image.width, 0))
    combined.save(OUTPUT_PATH)
    print(f"Saved side-by-side output: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
