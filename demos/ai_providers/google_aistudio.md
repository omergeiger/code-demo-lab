# Google AI Studio

> Notes as of June 2026; prices, plans and model lineups change often. Check the vendor's site for current details.

`aistudio.google.com` - Google's browser-based playground for Gemini models.

## Core Playground Modes

- **Prompt** - single-turn freeform prompting
- **Chat** - multi-turn conversations with system instructions
- **Stream Realtime** - live audio/video input (camera, mic) with real-time Gemini responses; unique vs. competitors

## Things Worth Experimenting With

**Multimodal inputs** - Gemini's standout capability:
- Upload PDFs, images, audio files, or YouTube URLs directly into prompts
- Long-context document Q&A (Gemini 1.5/2.0 supports 1M+ token context)

**Grounding** - toggle "Google Search" grounding to give the model live web access

**Code execution** - built-in Python sandbox; model can write and run code to answer questions

**Structured output** - configure a JSON schema and force the model to respond in that format; useful for extraction tasks

**Function/tool calling** - define tools in the UI and see how the model decides to call them

**System instructions** - test how different system prompts shape model behavior

**Get code** - exports any prompt as Python, JavaScript, or curl using the Gemini SDK; bridges playground to actual code

## Models to Compare

- **Gemini 2.5 Pro** - strongest reasoning, supports thinking mode
- **Gemini 2.5 Flash** - faster/cheaper, still very capable
- **Gemini 2.0 Flash Lite** - fastest, lowest cost

## What's Unique vs. OpenAI Playground

- 1M token context window
- Realtime streaming (live camera/audio)
- YouTube URL ingestion - paste a video URL and ask detailed questions about it
