import argparse
import os
import urllib.request
from pathlib import Path

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

from ultralytics import YOLO

SAMPLE_URL = "https://ultralytics.com/images/bus.jpg"
SAMPLE_PATH = Path(__file__).parent / "sample.jpg"
OUTPUT_PATH = Path(__file__).parent / "output.jpg"


def ensure_sample():
    if not SAMPLE_PATH.exists():
        print("Downloading sample image...")
        urllib.request.urlretrieve(SAMPLE_URL, SAMPLE_PATH)


def main():
    parser = argparse.ArgumentParser(description="YOLOv8 object detection demo")
    parser.add_argument("image", nargs="?", default=str(SAMPLE_PATH), help="Path to input image")
    args = parser.parse_args()

    ensure_sample()

    model = YOLO("yolov8n.pt")  # downloads ~6 MB on first run

    # device=None lets Ultralytics pick (CUDA > MPS > CPU); DEVICE overrides
    results = model(args.image, verbose=False, device=os.environ.get("DEVICE") or None)
    result = results[0]

    result.save(filename=str(OUTPUT_PATH))
    print(f"Saved annotated image: {OUTPUT_PATH}")
    print(f"\nDetections ({len(result.boxes)} objects):")
    for box in sorted(result.boxes, key=lambda b: float(b.conf), reverse=True):
        label = result.names[int(box.cls)]
        conf = float(box.conf)
        x1, y1, x2, y2 = (int(v) for v in box.xyxy[0])
        print(f"  {label:<20} conf={conf:.2f}  box=({x1},{y1})-({x2},{y2})")


if __name__ == "__main__":
    main()
