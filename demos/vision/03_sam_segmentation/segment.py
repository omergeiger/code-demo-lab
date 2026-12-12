import argparse
import os
import urllib.request
from pathlib import Path

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import torch
from PIL import Image
from segment_anything import SamPredictor, sam_model_registry

CHECKPOINT_URL = "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth"
CHECKPOINT_PATH = Path(__file__).parent / "sam_vit_b_01ec64.pth"
SAMPLE_URL = "https://raw.githubusercontent.com/facebookresearch/segment-anything/main/notebooks/images/truck.jpg"
SAMPLE_PATH = Path(__file__).parent / "sample.jpg"
OUTPUT_PATH = Path(__file__).parent / "output.jpg"

MASK_COLORS = [(0.2, 0.8, 0.2), (0.8, 0.2, 0.2), (0.2, 0.4, 0.9)]


def download_if_missing(path, url):
    if not path.exists():
        print(f"Downloading {path.name} ...")
        urllib.request.urlretrieve(url, path)


def overlay_mask(ax, mask, color):
    rgba = np.zeros((*mask.shape, 4), dtype=float)
    rgba[mask] = [*color, 0.5]
    ax.imshow(rgba)


def main():
    parser = argparse.ArgumentParser(description="SAM ViT-B promptable segmentation")
    parser.add_argument("image", nargs="?", help="Path to input image (default: sample truck)")
    parser.add_argument("--point", metavar="X,Y", help="Foreground point prompt (default: image center)")
    parser.add_argument("--box", metavar="X1,Y1,X2,Y2", help="Bounding-box prompt; overrides --point")
    args = parser.parse_args()

    download_if_missing(CHECKPOINT_PATH, CHECKPOINT_URL)
    image_path = Path(args.image) if args.image else SAMPLE_PATH
    if not args.image:
        download_if_missing(SAMPLE_PATH, SAMPLE_URL)

    image = np.array(Image.open(image_path).convert("RGB"))
    h, w = image.shape[:2]

    device = os.environ.get("DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device:  {device}")
    print(f"Image:   {image_path.name}  ({w}x{h})")

    sam = sam_model_registry["vit_b"](checkpoint=str(CHECKPOINT_PATH))
    sam.to(device=device)
    predictor = SamPredictor(sam)
    predictor.set_image(image)

    if args.box:
        x1, y1, x2, y2 = map(int, args.box.split(","))
        input_box = np.array([x1, y1, x2, y2])
        masks, scores, _ = predictor.predict(box=input_box, multimask_output=False)
        prompt_type = "box"
    else:
        px, py = map(int, args.point.split(",")) if args.point else (w // 2, h // 2)
        masks, scores, _ = predictor.predict(
            point_coords=np.array([[px, py]]),
            point_labels=np.array([1]),
            multimask_output=True,
        )
        prompt_type = "point"

    best = int(np.argmax(scores))
    print(f"Prompt:  {prompt_type}")
    print(f"Masks:   {len(masks)}")
    for i, (mask, score) in enumerate(zip(masks, scores)):
        tag = "  <-- best" if i == best else ""
        print(f"  [{i}] score={score:.3f}  area={mask.sum()} px{tag}")

    # --- visualize ---
    n_masks = len(masks)
    fig, axes = plt.subplots(1, n_masks + 1, figsize=(5 * (n_masks + 1), 5))

    axes[0].imshow(image)
    if prompt_type == "box":
        rect = patches.Rectangle((x1, y1), x2 - x1, y2 - y1, linewidth=2, edgecolor="lime", facecolor="none")
        axes[0].add_patch(rect)
    else:
        axes[0].plot(px, py, marker="*", color="lime", markersize=16, markeredgecolor="black", markeredgewidth=0.8)
    axes[0].set_title("Prompt")
    axes[0].axis("off")

    for i, (mask, score) in enumerate(zip(masks, scores)):
        ax = axes[i + 1]
        ax.imshow(image)
        overlay_mask(ax, mask, MASK_COLORS[i % len(MASK_COLORS)])
        star = " *" if i == best else ""
        ax.set_title(f"Mask {i}{star}  score={score:.3f}")
        ax.axis("off")

    plt.suptitle(f"SAM ViT-B — {prompt_type} prompt", fontsize=13)
    plt.tight_layout()
    plt.savefig(OUTPUT_PATH, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Output:  {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
