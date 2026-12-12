import os
import random
from pathlib import Path

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import torch
import torch.nn as nn
import torch.optim as optim
from PIL import Image, ImageDraw
from torch.utils.data import DataLoader, Subset, TensorDataset
from torchvision import datasets
from transformers import CLIPModel, CLIPProcessor

CLASSES = [
    "AnnualCrop", "Forest", "HerbaceousVegetation", "Highway", "Industrial",
    "Pasture", "PermanentCrop", "Residential", "River", "SeaLake",
]
PROMPTS = [
    "a satellite image of annual crop farmland",
    "a satellite image of a dense forest",
    "a satellite image of herbaceous vegetation",
    "a satellite image of a highway",
    "a satellite image of an industrial area",
    "a satellite image of pasture land",
    "a satellite image of permanent crop fields",
    "a satellite image of a residential neighborhood",
    "a satellite image of a river",
    "a satellite image of a sea or lake",
]

DATA_ROOT = Path(__file__).parent / "data" / "eurosat"  # gitignored
OUTPUT_PATH = Path(__file__).parent / "output.jpg"
MODEL_ID = "openai/clip-vit-base-patch32"
TRAIN_SIZE = 5_000
TEST_SIZE = 1_500
PROBE_EPOCHS = 15
LR = 3e-3
SEED = 42


def pil_collate(batch):
    images, labels = zip(*batch)
    return list(images), torch.tensor(labels)


def image_features(model, pixel_values):
    out = model.vision_model(pixel_values=pixel_values)
    f = model.visual_projection(out.pooler_output)
    return f / f.norm(dim=-1, keepdim=True)


def extract_features(model, processor, subset, device):
    loader = DataLoader(subset, batch_size=128, collate_fn=pil_collate, num_workers=0)
    feats, labels = [], []
    for i, (imgs, lbls) in enumerate(loader):
        inputs = processor(images=imgs, return_tensors="pt").to(device)
        with torch.no_grad():
            f = image_features(model, inputs["pixel_values"])
        feats.append(f.cpu())
        labels.append(lbls)
        print(f"  {min((i + 1) * 128, len(subset))}/{len(subset)}", end="\r")
    print()
    return torch.cat(feats), torch.cat(labels)


def train_probe(train_feats, train_labels):
    probe = nn.Linear(train_feats.shape[1], len(CLASSES))
    opt = optim.Adam(probe.parameters(), lr=LR)
    crit = nn.CrossEntropyLoss()
    loader = DataLoader(TensorDataset(train_feats, train_labels), batch_size=512, shuffle=True)
    probe.train()
    for ep in range(PROBE_EPOCHS):
        total = 0.0
        for x, y in loader:
            loss = crit(probe(x), y)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item()
        if (ep + 1) % 5 == 0:
            print(f"  Epoch {ep + 1}/{PROBE_EPOCHS}  loss={total / len(loader):.3f}")
    probe.eval()
    return probe


def save_grid(model, processor, probe, text_embeds, test_subset, zs_acc, lp_acc, device):
    random.seed(SEED + 1)
    sample_idx = random.sample(range(len(test_subset)), 20)
    imgs_pil, truths = [], []
    for i in sample_idx:
        img, lbl = test_subset[i]
        imgs_pil.append(img.convert("RGB"))
        truths.append(lbl)

    inputs = processor(images=imgs_pil, return_tensors="pt").to(device)
    with torch.no_grad():
        feats = image_features(model, inputs["pixel_values"])
    zs_preds = (feats @ text_embeds.to(device).T).argmax(dim=-1).cpu().tolist()
    lp_preds = probe(feats.cpu()).argmax(dim=-1).tolist()

    cell_w, cell_h, header_h, cols = 150, 120, 44, 5
    canvas = Image.new("RGB", (cols * cell_w, 4 * cell_h + header_h), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (8, 6),
        f"EuroSAT  |  zero-shot: {zs_acc:.1%}  →  linear probe: {lp_acc:.1%}  (+{lp_acc - zs_acc:.1%})",
        fill=(255, 230, 80),
    )
    draw.text(
        (8, 26),
        "ZS row = zero-shot   LP row = linear probe   green=correct  red=wrong",
        fill=(130, 130, 130),
    )

    for idx, (img, true, zs, lp) in enumerate(zip(imgs_pil, truths, zs_preds, lp_preds)):
        row, col = divmod(idx, cols)
        x = col * cell_w
        y = header_h + row * cell_h
        canvas.paste(img.resize((cell_w, cell_h - 38)), (x, y))
        draw.rectangle([x, y + cell_h - 38, x + cell_w - 1, y + cell_h - 20],
                       fill=(40, 160, 40) if zs == true else (160, 40, 40))
        draw.rectangle([x, y + cell_h - 19, x + cell_w - 1, y + cell_h - 1],
                       fill=(40, 160, 40) if lp == true else (160, 40, 40))
        draw.text((x + 3, y + cell_h - 37), f"ZS: {CLASSES[zs][:16]}", fill=(230, 230, 230))
        draw.text((x + 3, y + cell_h - 18), f"LP: {CLASSES[lp][:16]}", fill=(230, 230, 230))

    canvas.save(OUTPUT_PATH)
    print(f"Saved: {OUTPUT_PATH}")


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)

    device = os.environ.get("DEVICE") or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")

    print(f"Loading {MODEL_ID} ...")
    model = CLIPModel.from_pretrained(MODEL_ID).to(device)
    processor = CLIPProcessor.from_pretrained(MODEL_ID)
    model.eval()

    print(f"Downloading EuroSAT to {DATA_ROOT} ...")
    full = datasets.EuroSAT(root=str(DATA_ROOT), download=True, transform=None)
    print(f"  Dataset: {len(full)} images, {len(full.classes)} classes")

    indices = list(range(len(full)))
    random.shuffle(indices)
    train_set = Subset(full, indices[:TRAIN_SIZE])
    test_set = Subset(full, indices[TRAIN_SIZE : TRAIN_SIZE + TEST_SIZE])

    print("Encoding text prompts ...")
    text_inputs = processor(text=PROMPTS, return_tensors="pt", padding=True).to(device)
    with torch.no_grad():
        text_out = model.text_model(**text_inputs)
        text_embeds = model.text_projection(text_out.pooler_output)
        text_embeds = (text_embeds / text_embeds.norm(dim=-1, keepdim=True)).cpu()

    print(f"Extracting train features ({TRAIN_SIZE} images) ...")
    train_feats, train_labels = extract_features(model, processor, train_set, device)

    print(f"Extracting test features ({TEST_SIZE} images) ...")
    test_feats, test_labels = extract_features(model, processor, test_set, device)

    zs_acc = (
        (test_feats @ text_embeds.T).argmax(dim=-1) == test_labels
    ).float().mean().item()
    print(f"\nZero-shot accuracy:  {zs_acc:.1%}")

    print(f"\nTraining linear probe ({TRAIN_SIZE} examples, {PROBE_EPOCHS} epochs) ...")
    probe = train_probe(train_feats, train_labels)

    with torch.no_grad():
        lp_acc = (probe(test_feats).argmax(dim=-1) == test_labels).float().mean().item()

    print("\n" + "=" * 50)
    print(f"  {'Method':<28} {'Accuracy':>8}")
    print("-" * 50)
    print(f"  {'CLIP zero-shot':<28} {zs_acc:>8.1%}")
    print(f"  {'Linear probe  (5k train)':<28} {lp_acc:>8.1%}")
    print(f"  {'Improvement':<28} {lp_acc - zs_acc:>+8.1%}")
    print("=" * 50)

    save_grid(model, processor, probe, text_embeds, test_set, zs_acc, lp_acc, device)


if __name__ == "__main__":
    main()
