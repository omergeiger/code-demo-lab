import os
from pathlib import Path
import sys
import urllib.request

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch
from PIL import Image
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "vikhyatk/moondream2"
REVISION = "2024-08-26"
SAMPLE_URL = "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/pipeline-cat-chonk.jpeg"
DEMO_DIR = Path(__file__).parent

DEFAULT_QUESTIONS = [
    "What is the main subject of this image?",
    "Describe what is happening in the scene.",
    "What colors are most prominent?",
]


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


def get_sample_image():
    p = DEMO_DIR / "sample.jpg"
    if not p.exists():
        print("Downloading sample image...")
        urllib.request.urlretrieve(SAMPLE_URL, p)
    return p


def main():
    args = sys.argv[1:]
    assume_yes = any(a in ("-y", "--yes") for a in args)
    args = [a for a in args if a not in ("-y", "--yes")]
    image_path = Path(args[0]) if args else get_sample_image()
    questions = args[1:] if len(args) > 1 else DEFAULT_QUESTIONS

    device = os.environ.get("DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")
    confirm_download(MODEL_ID, "~3.7 GB", assume_yes=assume_yes, revision=REVISION)
    print(f"Loading moondream2 (~3.7 GB, downloads once)...")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        revision=REVISION,
        trust_remote_code=True,
        torch_dtype=torch.float16,
    ).to(device).eval()

    image = Image.open(image_path).convert("RGB")
    enc = model.encode_image(image)
    print(f"Image: {image_path.name}  ({image.width}×{image.height})\n")

    for q in questions:
        raw = model.answer_question(enc, q, tokenizer)
        answer = raw["answer"] if isinstance(raw, dict) else raw
        print(f"Q: {q}")
        print(f"A: {answer}\n")


if __name__ == "__main__":
    main()
