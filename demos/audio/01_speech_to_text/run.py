import argparse
import os

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

import numpy as np
import soundfile as sf
import torch
from transformers import Wav2Vec2Processor, Wav2Vec2ForCTC

MODEL_ID = "facebook/wav2vec2-base-960h"


def load_audio_from_file(path: str):
    waveform, sample_rate = sf.read(path)
    if waveform.ndim > 1:
        waveform = waveform.mean(axis=1)
    if sample_rate != 16_000:
        import librosa
        waveform = librosa.resample(waveform.astype(np.float32), orig_sr=sample_rate, target_sr=16_000)
    return waveform.astype(np.float32)


def load_sample_audio():
    import io
    from datasets import load_dataset, Audio
    print("No audio file provided - loading a LibriSpeech sample from HuggingFace...")
    ds = load_dataset("hf-internal-testing/librispeech_asr_demo", "clean", split="validation")
    # decode=False returns raw bytes so we can use soundfile instead of torchcodec
    ds = ds.cast_column("audio", Audio(decode=False))
    sample = ds[0]
    raw = sample["audio"]
    buf = io.BytesIO(raw["bytes"]) if raw.get("bytes") else raw["path"]
    waveform, sample_rate = sf.read(buf)
    if sample_rate != 16_000:
        import librosa
        waveform = librosa.resample(waveform.astype(np.float32), orig_sr=sample_rate, target_sr=16_000)
    print(f"Reference text: {sample['text']}")
    return waveform.astype(np.float32)


def transcribe(waveform: np.ndarray) -> str:
    processor = Wav2Vec2Processor.from_pretrained(MODEL_ID)
    device = os.environ.get("DEVICE") or (
        "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    model = Wav2Vec2ForCTC.from_pretrained(MODEL_ID).to(device)
    model.eval()

    inputs = processor(waveform, sampling_rate=16_000, return_tensors="pt", padding=True)
    with torch.no_grad():
        logits = model(input_values=inputs.input_values.to(device)).logits

    predicted_ids = torch.argmax(logits, dim=-1).cpu()
    return processor.batch_decode(predicted_ids)[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcribe speech using wav2vec2-base-960h")
    parser.add_argument("audio", nargs="?", default=None, help="Path to a WAV file (any sample rate, mono/stereo)")
    args = parser.parse_args()

    waveform = load_audio_from_file(args.audio) if args.audio else load_sample_audio()
    result = transcribe(waveform)
    print(f"Transcription: {result}")
