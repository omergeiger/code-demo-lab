# Demo 6 — Visual Q&A with moondream2

Loads moondream2, encodes an image, and answers free-form natural-language questions about it. Prints answers to stdout.

**Model:** moondream2 (`vikhyatk/moondream2`, revision `2024-08-26`)  
**Size:** ~1.86B parameters (~3.7 GB download, float16)  
**Training data:** LAION, CC3M, and synthetic VQA pairs (~22M examples)  
**Hardware:** MPS on Apple Silicon; falls back to CPU (slow: the model loads in float16, which CPUs handle poorly)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# Use the sample image (downloaded on first run) with three default questions
python ask.py

# Use your own image
python ask.py path/to/image.jpg

# Use your own image and custom questions
python ask.py path/to/image.jpg "Who is in this photo?" "What time of day is it?"
```

On first run the model weights (~3.7 GB) are downloaded from HuggingFace and cached in `~/.cache/huggingface/`. The script asks before this download; pass `--yes` to skip the question. The sample image is also fetched on first run. Inference on M2 (MPS) takes 5–15 seconds per question depending on answer length.

---

## Model Background

### What problem it solves

Traditional CV models answer fixed questions: "which of these 1000 classes?" or "where is the bounding box?". Visual Q&A models answer *arbitrary* natural-language questions about an image — "Is the cat looking at the camera?", "What brand of coffee is on the table?", "How many people are wearing hats?". The answer is generated text, not a class index or a coordinate.

Moondream2 is a small VLM (vision-language model) that targets this task at minimal parameter count. The goal is "as small as possible while remaining genuinely useful" — competitive quality at a scale that runs locally without a GPU.

### Architecture

VLMs connect a vision encoder to a language model via a learned projection:

```
image → [vision encoder] → image embeddings → [projection] → visual tokens
                                                                     ↓
                                          [language model] ← text tokens + visual tokens
                                                  ↓
                                           generated answer
```

**Vision encoder:** SigLIP ViT-SO400M — a Vision Transformer pre-trained with a sigmoid pairwise contrastive loss (SigLIP) rather than the standard softmax. Images are resized to 378×378 and split into 14×14 patches. The encoder produces a sequence of patch embeddings (~729 tokens for the full image).

**Language model:** Phi-1.5 (~1.3B params) — a compact decoder-only transformer trained on high-quality synthetic code and text. Chosen for strong reasoning in a small footprint.

**Projection:** A two-layer MLP maps vision encoder output dimensions into Phi's token embedding space. Only this layer and the LM are fine-tuned on vision-language data; the vision encoder is typically frozen.

**Total:** ~1.86B parameters.

### Model Variants

| Model | Params | Notes |
|-------|--------|-------|
| moondream1 | ~1.6B | Earlier generation; weaker instruction following |
| moondream2 (this demo) | ~1.86B | Current; improved VQA quality and captioning |

No tiny or large variants — the project's explicit goal is a single small model.

### Training Data

- **LAION-5B / CC3M subsets** — broad image-caption coverage for visual grounding
- **Synthetic VQA pairs** — GPT-4V-generated question-answer pairs over diverse images; critical for instruction-following behavior (asking "what", "how many", "why" style questions)
- **LLaVA-Instruct** — curated instruction-tuning dataset from visual conversations

The synthetic data is the main driver of question-answering quality. Without it, models trained only on captions can describe images but struggle to answer specific questions.

### Key Concepts

**Image tokenization:** The 378×378 input is divided into 27×27 = 729 patches. Each patch becomes a token fed to the language model, the same way words are tokens. The language model "reads" the image as a sequence of visual tokens followed by the text question.

**Causal generation:** Answers are generated auto-regressively: the model predicts one token at a time, conditioned on all previous tokens (visual + text + already-generated answer). This is why longer answers take proportionally longer.

**Visual grounding vs. hallucination:** The model can confabulate details not visible in the image, especially for uncommon objects or fine-grained attributes. Treat answers as probabilistic — verify against the image for high-stakes use.

**Encode-once, query-many:** `model.encode_image(image)` runs the vision encoder (the expensive part) once. You can then call `answer_question(enc, q, tokenizer)` with multiple questions without re-encoding.

### Practical Considerations

- **Resolution:** Input is resized to 378×378. Fine details in large images (small text, distant faces) may be lost. Higher-res tiling (processing image crops separately) is a known extension not implemented here.
- **Answer length:** Answers are capped by the model's context window. For "describe the scene" style questions, expect 1–3 sentences.
- **Speed:** MPS gives 3–5× speedup over CPU. Each question takes ~5–15 s on M2 MPS; ~30–60 s on CPU.
- **Revision pinning:** The `REVISION = "2024-08-26"` constant in `ask.py` pins to a specific model snapshot. The model's custom code (`trust_remote_code=True`) can change between commits — pinning avoids silent API breaks on re-download. Later revisions (post-2025) added a native `pyvips` dependency and were redesigned around a `HfMoondream` class incompatible with this script; use this revision for the transformers-based API.
- **Fine-tuning:** Not supported via this script. Moondream2 can be LoRA fine-tuned on domain-specific VQA pairs using the HuggingFace `Trainer` + PEFT — useful when you have consistent question types (e.g., medical imaging, satellite imagery).
- **Export:** The model can be converted to ONNX for edge deployment; moondream also maintains a separate GGUF-quantized release (~900 MB) via their `moondream` PyPI package.
