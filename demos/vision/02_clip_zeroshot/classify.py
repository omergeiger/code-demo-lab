import argparse
import os
import urllib.request
from pathlib import Path

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch
from PIL import Image, ImageDraw
from transformers import CLIPModel, CLIPProcessor

SAMPLE_URL = "https://ultralytics.com/images/zidane.jpg"
SAMPLE_PATH = Path(__file__).parent / "sample.jpg"
OUTPUT_PATH = Path(__file__).parent / "output.jpg"

DEFAULT_LABELS = [
    "a photo of a person", "a photo of a crowd", "a sporting event",
    "a street scene", "a photo of a cat", "a photo of a car",
    "a concert or performance", "a nature scene", "a photo of food",
    "an indoor scene",
]

MODEL_ID = "openai/clip-vit-base-patch32"


def ensure_sample():
    if not SAMPLE_PATH.exists():
        print("Downloading sample image...")
        req = urllib.request.Request(SAMPLE_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as resp:
            SAMPLE_PATH.write_bytes(resp.read())


def save_output(image: Image.Image, results: list[tuple[str, float]]):
    img = image.copy().convert("RGB")
    draw = ImageDraw.Draw(img)
    y = 10
    for label, prob in results[:5]:
        bar_w = int(prob * 300)
        draw.rectangle([8, y, 8 + bar_w, y + 18], fill=(50, 180, 50))
        draw.text((10, y + 1), f"{label}: {prob:.1%}", fill=(255, 255, 255))
        y += 24
    img.save(OUTPUT_PATH)
    print(f"Saved annotated image: {OUTPUT_PATH}")


def main():
    parser = argparse.ArgumentParser(description="CLIP zero-shot image classification demo")
    parser.add_argument("image", nargs="?", default=str(SAMPLE_PATH), help="Path to input image")
    parser.add_argument(
        "--labels",
        default=",".join(DEFAULT_LABELS),
        help="Comma-separated candidate labels (default: 10 everyday categories)",
    )
    args = parser.parse_args()

    ensure_sample()

    labels = [l.strip() for l in args.labels.split(",")]

    device = os.environ.get("DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Using device: {device}")
    print(f"Loading {MODEL_ID} ...")

    model = CLIPModel.from_pretrained(MODEL_ID).to(device)
    processor = CLIPProcessor.from_pretrained(MODEL_ID)

    image = Image.open(args.image)
    inputs = processor(text=labels, images=image, return_tensors="pt", padding=True).to(device)

    with torch.no_grad():
        outputs = model(**inputs)
        probs = outputs.logits_per_image.softmax(dim=-1)[0]

    results = sorted(zip(labels, probs.tolist()), key=lambda x: x[1], reverse=True)

    print(f"\nZero-shot classification  ({len(labels)} candidate labels)")
    print(f"{'Label':<30} {'Prob':>6}  Bar")
    print("-" * 55)
    for label, prob in results:
        bar = "█" * int(prob * 40)
        print(f"  {label:<28} {prob:>5.1%}  {bar}")

    save_output(image, results)


if __name__ == "__main__":
    main()
