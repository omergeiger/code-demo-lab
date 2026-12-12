# 01 - Speech to Text (ASR)

Transcribes speech audio to text using **wav2vec2-base-960h** from Facebook/Meta.
Run with no arguments to auto-download a LibriSpeech sample, or pass your own WAV file.

**Model:** `facebook/wav2vec2-base-960h` (~95M params, ~360 MB download, cached in `~/.cache/huggingface/`)  
**First run:** downloads the model and a small LibriSpeech demo dataset (`hf-internal-testing/librispeech_asr_demo`)  
**Hardware:** CPU (the script does not move the model to a GPU; fast enough for short clips)

## What it shows

**wav2vec2** is a self-supervised transformer pre-trained on raw audio waveforms.
The base model learns powerful speech representations via a contrastive task on
masked audio - similar to how BERT masks tokens. The `-960h` suffix means it was
then fine-tuned with CTC (Connectionist Temporal Classification) on 960 hours of
labeled LibriSpeech data, mapping raw audio directly to character sequences.

CTC handles variable-length alignment between input frames and output tokens
without needing an explicit alignment step - the decoder marginalizes over all
valid alignments at training time, and at inference a greedy argmax + blank
collapsing recovers the most likely transcript.

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py                        # uses a built-in LibriSpeech sample
python run.py path/to/audio.wav      # your own file (any sample rate, mono/stereo)
```

## Key concepts

| Concept | Where |
|---------|-------|
| Wav2Vec2 feature extraction | `Wav2Vec2Processor` |
| CTC decoding (greedy argmax) | `transcribe()` - `torch.argmax` + `batch_decode` |
| Automatic resampling to 16kHz | `load_audio_from_file()` via librosa |
| HuggingFace sample fallback | `load_sample_audio()` via datasets |
