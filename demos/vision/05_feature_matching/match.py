import os
from pathlib import Path
import sys
import urllib.request

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lightglue import LightGlue, SuperPoint
from lightglue.utils import load_image, rbd
from lightglue.viz2d import plot_images, plot_matches

SAMPLE_URLS = [
    "https://github.com/cvg/LightGlue/raw/main/assets/sacre_coeur1.jpg",
    "https://github.com/cvg/LightGlue/raw/main/assets/sacre_coeur2.jpg",
]

DEMO_DIR = Path(__file__).parent


def get_sample_images():
    paths = []
    for url in SAMPLE_URLS:
        name = url.split("/")[-1]
        p = DEMO_DIR / name
        if not p.exists():
            print(f"Downloading {name}...")
            urllib.request.urlretrieve(url, p)
        paths.append(p)
    return paths


def main():
    if len(sys.argv) == 3:
        paths = [Path(sys.argv[1]), Path(sys.argv[2])]
    else:
        paths = get_sample_images()

    device = torch.device(os.environ.get("DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"))
    print(f"Device: {device}")

    torch.set_grad_enabled(False)
    extractor = SuperPoint(max_num_keypoints=1024).eval().to(device)
    matcher = LightGlue(features="superpoint").eval().to(device)

    image0 = load_image(paths[0]).to(device)
    image1 = load_image(paths[1]).to(device)

    feats0 = extractor.extract(image0)
    feats1 = extractor.extract(image1)
    matches01 = matcher({"image0": feats0, "image1": feats1})
    feats0, feats1, matches01 = [rbd(x) for x in [feats0, feats1, matches01]]

    kpts0 = feats0["keypoints"]
    kpts1 = feats1["keypoints"]
    matches = matches01["matches"]
    m_kpts0 = kpts0[matches[..., 0]].cpu()
    m_kpts1 = kpts1[matches[..., 1]].cpu()

    n0, n1, nm = len(kpts0), len(kpts1), len(matches)
    print(f"Keypoints  image0: {n0}  image1: {n1}")
    print(f"Matches:   {nm}  ({100 * nm / min(n0, n1):.1f}% of smaller set)")

    output = DEMO_DIR / "output.jpg"
    plot_images([image0.cpu(), image1.cpu()])
    plot_matches(m_kpts0, m_kpts1, color="lime", lw=0.5, ps=3, a=0.6)
    plt.savefig(output, bbox_inches="tight", dpi=120)
    plt.close()
    print(f"Saved → {output}")


if __name__ == "__main__":
    main()
