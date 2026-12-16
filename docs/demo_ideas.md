# Demo Ideas Backlog

Domains: `vision` · `nlp` · `audio` · `image_gen` · `agents` · `serving` · `multimodal` · `tabular` · `rl` · `timeseries` · `ai_providers`

Up to 5 proposed ideas per domain, ordered by priority. Done demos are listed for completeness.

---

## Vision

| # | Name | Description | Why |  Status |
|---|------|-------------|-----|---------|
| 01 | YOLOv8 Object Detection | Run YOLOv8n on an image; output annotated bounding boxes + confidence scores | Most-used real-time detection backbone; instant visual payoff | ✅ Done |
| 02 | CLIP Zero-shot Classification | Classify any image against runtime text labels — no training required | Shows the power of vision-language pretraining; no label set needed | ✅ Done |
| 03 | SAM Promptable Segmentation | Segment any object via a point or bounding box prompt using Meta's SAM ViT-B | Demonstrates prompt-driven segmentation; foundational for downstream editing | ✅ Done |
| 04 | Depth Anything v2 | Produce a colorized monocular depth map from a single RGB image | Monocular depth is key for robotics, AR, 3D reconstruction | ✅ Done |
| 05 | Feature Matching (LightGlue + SuperPoint) | Match keypoints across two views of the same scene; visualize match lines | Core to SLAM, 3D reconstruction, and image stitching pipelines | ✅ Done |
| 06 | Moondream2 Visual Q&A | Answer free-form natural language questions about an image | Shows a tiny but capable VLM; bridges vision and language | ✅ Done |
| 07 | CLIP Fine-tune: Linear Probe on EuroSAT | Compare zero-shot CLIP vs. a trained linear probe on satellite imagery | Illustrates transfer learning mechanics; shows when fine-tuning is worth it | ✅ Done |
| 08 | OCR with TrOCR | Extract printed/handwritten text from images using Microsoft's TrOCR | OCR is everywhere in document pipelines; shows encoder-decoder vision-language | 📋 Proposed |
| 09 | Optical Flow with RAFT | Visualize per-pixel motion between video frames using RAFT | Foundational for video understanding, action recognition, and tracking | 📋 Proposed |
| 10 | Pose Estimation with ViTPose | Detect 2D human body keypoints on a photo | Pose is a key primitive for sports analytics, AR, and gesture control | 📋 Proposed |

---

## NLP

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Semantic Search with Sentence Transformers | Embed a corpus with `all-MiniLM`; query with cosine similarity | Dense retrieval is the foundation of every RAG and search system | 📋 Proposed |
| 02 | Text Classification Fine-tune (DistilBERT) | Fine-tune DistilBERT on a sentiment dataset; compare to zero-shot baseline | Shows the full supervised NLP loop; highlights when fine-tuning beats prompting | 📋 Proposed |
| 03 | Named Entity Recognition with spaCy | Run NER on news text; visualize entity spans with displacy | NER is a workhorse for information extraction in legal, medical, finance | 📋 Proposed |
| 04 | Abstractive Summarization with BART | Summarize long documents with `facebook/bart-large-cnn` | Seq2seq summarization is one of the most practical NLP tasks in production | 📋 Proposed |
| 05 | Topic Modeling with BERTopic | Cluster a text corpus into topics using BERTopic's embedding+UMAP+HDBSCAN pipeline | Unsupervised text mining; shows how embeddings enable non-parametric clustering | 📋 Proposed |

### NLP / Common Libraries

Short demos showing foundational NLP libraries in their natural pairings. Lives under `demos/nlp/common_libraries/`. Full specs in [`demos/nlp/common_libraries/README.md`](../demos/nlp/common_libraries/README.md).

| # | Name | Libraries | Description | Status |
|---|------|-----------|-------------|--------|
| CL01 | Text Preprocessing Fundamentals | spaCy + NLTK | Tokenization, lemmatization vs. stemming, stopwords, NER, WordNet — side by side | ✅ Done |
| CL02 | Classical Text Classification | spaCy + scikit-learn | spaCy lemmatization feeding TF-IDF + Naive Bayes on 20 Newsgroups | ✅ Done |
| CL03 | Word Embeddings & Semantic Similarity | Gensim + spaCy | Train Word2Vec on a corpus; compare nearest neighbors vs. spaCy's pretrained GloVe vectors | 📋 Proposed |
| CL04 | Information Extraction Pipeline | spaCy + regex | Combine regex patterns and spaCy Matcher/EntityRuler to extract structured data from free text | 📋 Proposed |
| CL05 | Corpus Analysis & Visualization | NLTK + matplotlib | FreqDist, bigram collocations, concordance, and word cloud on a Gutenberg corpus | 📋 Proposed |

---

## Audio

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Speech-to-Text with wav2vec2 | Transcribe speech using facebook/wav2vec2-base-960h; CTC decoding; auto-downloads a LibriSpeech sample if no file given | Shows self-supervised pre-training + CTC fine-tune for end-to-end ASR | ✅ Done |
| 01b | Speech-to-Text with Whisper | Transcribe an audio file with OpenAI Whisper; show word-level timestamps | Whisper is the go-to STT baseline; timestamps unlock downstream uses | 📋 Proposed |
| 02 | Text-to-Speech with Coqui TTS | Generate natural-sounding speech from text using a pretrained VITS model | TTS is increasingly embedded in apps; good counterpart to Whisper STT | 📋 Proposed |
| 03 | Audio Classification with wav2vec 2.0 | Classify environmental sounds (ESC-50) using a fine-tuned wav2vec model | Shows how self-supervised audio representations transfer to classification | 📋 Proposed |
| 04 | Music Generation with MusicGen | Generate a short music clip from a text prompt using Meta's MusicGen-small | Creative generation; demonstrates autoregressive audio modeling | 📋 Proposed |
| 05 | Speaker Diarization with pyannote | Label "who spoke when" in a multi-speaker recording | Diarization unlocks meeting transcription; shows a practical multi-stage audio pipeline | 📋 Proposed |

---

## Image Generation

Local, free image generation and editing demos using diffusion / flow-matching models via HuggingFace `diffusers`. Lives under `demos/image_gen/`. These are image-**out** models - contrast the image-**in** vision models in the Vision/Multimodal domains. (None of this runs on Ollama, which is text-out only; see [`demos/ai_providers/06_ollama_local_llm/README.md`](../demos/ai_providers/06_ollama_local_llm/README.md).)

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Text-to-Image with FLUX.1 schnell | Generate images from text prompts using `diffusers` + FLUX.1 [schnell] (Apache-2.0); SDXL-Turbo documented as a lighter alternative | The best free local text-to-image model; teaches the diffusion / flow-matching pipeline end-to-end | ✅ Done |
| 02 | ControlNet Edge-to-Image | Generate images conditioned on a Canny edge map | Shows how conditioning signals constrain generation; key for design tools | 📋 Proposed |
| 03 | Image Inpainting with SDXL | Erase and regenerate a masked region in an existing photo | Inpainting is one of the most commercially useful generative capabilities | 📋 Proposed |
| 04 | Image Variation (img2img) | Transform a source image by blending its latent with a text prompt | Demonstrates latent space arithmetic; bridges editing and generation | 📋 Proposed |
| 05 | Text-to-Video with AnimateDiff-Lightning | Generate a short clip (16 frames, GIF + MP4) from a text prompt with a distilled 4-step AnimateDiff motion module on an SD1.5 base | Video gen is the frontier; shows how temporal attention layers extend diffusion | ✅ Done |

---

## Agents

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | RAG Pipeline (Retrieval-Augmented Generation) | Embed a document corpus, retrieve relevant chunks, answer questions with an LLM | RAG is the #1 production LLM pattern; shows every layer of the stack | ✅ Done |
| 02 | ReAct Agent with Tool Use | A local Ollama agent that reasons and calls tools (calculator, Wikipedia, datetime) via prompt-parsed actions | ReAct is the foundational agent loop; shows chain-of-thought + action interleaving | ✅ Done |
| 02a | ReAct Agent with Native Tool Calling | The same ReAct agent using Ollama's structured tool calling instead of prompt parsing | Shows what native tool calling removes: prompt engineering and regex parsing | ✅ Done |
| 03 | Function-calling Agent (Claude API) | Use Claude's native tool-use API to extract structured data and call typed functions | Shows structured output extraction; practical for any API integration task | ✅ Done |
| 03a | Code Interpreter Variant | Demo 03 with a single `run_python` tool: Claude writes code, sees the output, self-corrects (runs code unsandboxed) | Execution feedback; the local variant of row 04 | ✅ Done |
| 04 | Code Interpreter Agent | Agent that writes, executes, and debugs Python in a plain subprocess (no sandbox) | Demonstrates self-correcting code generation; shows why execution feedback matters | ✅ Done (03a) |
| 05 | Multi-Agent Pipeline | Researcher → Writer → Critic → Writer revision loop; Critic catches issues the Writer can't self-identify | Shows why specialized agents outperform a single agent on review tasks | ✅ Done |
| 06 | LangGraph Stateful Agent | A graph-based agent with typed shared state, conditional edges, and cycles — runs on local Ollama | LangGraph is the leading production framework; introduces state machines vs loops as a paradigm | ✅ Done |
| 07 | Pydantic AI Typed Agent | Agents that return validated Pydantic models instead of raw text; structured extraction with Claude (Anthropic API key) | Type-safe agents are the next abstraction above prompt → string; practical for any API integration | ✅ Done |
| 08 | smolagents Code Agent (HuggingFace) | Agent that writes and executes Python as its action layer instead of predefined tool schemas | Code-as-tool-use is fundamentally different from ReAct; shows HuggingFace's agent philosophy | ✅ Done |
| 09 | CrewAI Role-based Crew | Declarative multi-agent crew with role/goal/backstory; higher-level than hand-wired pipelines | CrewAI shows the declarative abstraction over agent orchestration; contrast to demo 05 | ✅ Done |
| 09a | CrewAI Hierarchical Crew | Same Researcher/Writer/Critic roles as 09 but with Process.hierarchical — a manager LLM dynamically delegates tasks at runtime instead of following a pre-declared sequence | Shows the contrast between static sequential wiring and dynamic manager-driven routing; manager can call agents multiple times or skip them | ✅ Done |
| 10 | LangSmith Tracing | Instrument a LangGraph agent with LangSmith; visualize node-level traces, latency, token counts, and state diffs per step | LangSmith is the native observability layer for LangGraph; shows what production agent monitoring looks like | 📋 Proposed |
| 11 | vLLM Local Inference Server | Serve a HuggingFace model via vLLM's OpenAI-compatible endpoint; run a smolagents CodeAgent against it | vLLM is the standard high-throughput inference server for self-hosted models; shows the OpenAIServerModel backend pattern | 📋 Proposed |
| 12 | LM Studio Local Model Backend | Run a GGUF model via LM Studio's local server; wire it to a smolagents agent via OpenAIServerModel | LM Studio is the easiest GUI path to running quantized local models; good contrast to Ollama for local inference | 📋 Proposed |
| 13 | TransformersModel In-process Inference | Load a small instruct model (Qwen2.5-0.5B) directly via HuggingFace `transformers`: tokenize, generate, decode in-process, with no HTTP layer | Shows what inference actually is at the library level — weights, tokenizer, forward pass, sampling — independent of any serving abstraction | ✅ Done |
| 13a | Pure PyTorch Inference | Demo 13 with every `transformers` call replaced by raw PyTorch (no KV cache) | Shows what the library abstracts: tokenization, the forward pass, sampling | ✅ Done |
| 14 | LightLLM Inference Server | Serve a model via LightLLM's OpenAI-compatible endpoint; run a smolagents agent against it | LightLLM (ModelTC) is a high-throughput inference server focused on memory efficiency and continuous batching; contrast to vLLM on serving architecture tradeoffs | 📋 Proposed |

---

## Serving

Model serving as a discipline in its own right — taking a trained model and putting it behind a reliable, fast endpoint. Lives under `demos/serving/`. Full section plan in [`demos/serving/README.md`](../demos/serving/README.md). Complements the LLM inference backends in the Agents section (11–14) by treating serving generically (any model type) with production concerns front and center.

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | FastAPI Model Server | Wrap a scikit-learn model in a typed `/predict` endpoint with Pydantic validation, a health check, and load-once startup | The from-scratch baseline every serving framework abstracts; makes later features concrete | 📋 Proposed |
| 02 | ONNX Runtime Optimized Inference | Export a PyTorch model to ONNX, run with onnxruntime, quantize to int8, benchmark latency vs native PyTorch | The "convert once, run fast anywhere" runtime layer beneath any server | ✅ Done |
| 03 | Dynamic Batching with BentoML | Server-side adaptive batching; measure throughput/p99 under concurrent load with batching off vs on | The highest-leverage serving optimization, and the first you'd never hand-write | 📋 Proposed |
| 04 | Scaling & Replicas with Ray Serve | Multiple model replicas behind one endpoint plus a multi-stage inference graph with independent scaling | The abstraction for "one instance is saturated" and multi-stage pipelines | 📋 Proposed |
| 05 | LLM Serving Throughput Benchmark | vLLM continuous batching + PagedAttention; plot tokens/sec vs concurrency against a naive baseline | Why LLMs spawned their own serving stack; ties the serving lens to agents 11/13 | 📋 Proposed |

---

## Multimodal

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Image Captioning with BLIP-2 | Generate natural language descriptions of images with BLIP-2 | Classic vision-language task; shows cross-modal generation with Q-Former architecture | 📋 Proposed |
| 02 | Visual Instruction Following with LLaVA | Give a multi-turn chat with an image in context using LLaVA-1.5 | Demonstrates instruction-tuned VLMs; richer than single-turn VQA | 📋 Proposed |
| 03 | Document Understanding with Donut | Parse a scanned receipt or form into structured JSON without an OCR step | End-to-end document parsing; shows vision transformers applied to structured extraction | 📋 Proposed |
| 04 | Cross-modal Retrieval (image ↔ text) | Given a text query, retrieve the best-matching image from a gallery (and vice versa) | Shows CLIP's shared embedding space; practical for any visual search product | 📋 Proposed |
| 05 | Florence-2 Unified Vision Tasks | Run grounding, captioning, and OCR from one model with task-prefixed prompts | Florence-2 shows the "one model, many tasks" paradigm emerging in vision | 📋 Proposed |

---

## Tabular

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | XGBoost Classification | Train XGBoost on Titanic (real missing values, native NaN handling) vs an imputed logistic regression baseline; hold-out + 5-fold CV, gain importance vs LR coefficients side by side | XGBoost wins most tabular Kaggle competitions; essential practitioner baseline | ✅ Done |
| 02 | SHAP Feature Importance | Explain any tree model's predictions with SHAP waterfall and beeswarm plots | Explainability is required in regulated industries; SHAP is the standard tool | 📋 Proposed |
| 03 | AutoML with AutoGluon | Let AutoGluon find the best model + features on a dataset in one `fit()` call | Shows how far automation has come; useful benchmark before custom tuning | 📋 Proposed |
| 04 | Anomaly Detection with Isolation Forest | Flag anomalous rows in a tabular dataset; visualize isolation scores | Anomaly detection is critical in fraud, ops, and data quality pipelines | 📋 Proposed |
| 05 | LightGBM with Optuna Tuning | Train LightGBM then use Optuna to tune hyperparameters with Bayesian search | Pairs the best fast gradient booster with the best tuning library | 📋 Proposed |

---

## Reinforcement Learning

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Q-table on FrozenLake | Implement tabular Q-learning from scratch on a grid world | Teaches the Bellman equation and value iteration with no neural network complexity | 📋 Proposed |
| 02 | DQN on CartPole | Train a Deep Q-Network to balance a pole using only pixel/state observations | DQN is the breakthrough that started deep RL; CartPole is the canonical benchmark | 📋 Proposed |
| 03 | PPO on LunarLander | Train a PPO agent to land a spacecraft using `stable-baselines3` | PPO is the most robust policy-gradient algorithm; LunarLander shows continuous reward shaping | 📋 Proposed |
| 04 | Multi-armed Bandit | Implement ε-greedy and UCB strategies; plot regret curves side by side | Bandits are the simplest exploration/exploitation setting; widely used in recommendation | ✅ Done |
| 05 | Reward Model Training (RLHF Toy) | Train a small reward model on preference pairs; show it ranking outputs | Demystifies RLHF, the technique behind ChatGPT; connects RL to LLM fine-tuning | 📋 Proposed |

---

## OOP Design Patterns

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| C1 | Singleton | Thread-safe logger with one global instance; verify identity across threads | Foundational creational pattern; shows the pitfalls of global state and how to do it right | ✅ Done |
| C2 | Factory Method | Shape renderer: subclass factories produce Circle/Square/Triangle | Decouples creation from use; the "open for extension, closed for modification" principle in action | ✅ Done |
| C3 | Abstract Factory | UI theme: Light/Dark factory each produces Button + Checkbox + TextBox | Families of related objects without specifying concrete classes; enforces consistency | ✅ Done |
| C4 | Builder | Fluent API to construct a Pizza with optional toppings, size, crust | Separates construction from representation; eliminates telescoping constructors | ✅ Done |
| C5 | Prototype | Clone a document template; mutate the clone without affecting the original | Cheap object creation when construction is expensive; shallow vs deep copy tradeoffs | ✅ Done |
| S1 | Adapter | Wrap a legacy payment JSON API so it satisfies a modern payment interface | Makes incompatible interfaces work together; the "plug adapter" of OOP | ✅ Done |
| S2 | Bridge | Remote control (abstraction) × Device (implementation): TV/Radio × Basic/Advanced | Decouples abstraction from implementation; prevents class explosion | ✅ Done |
| S3 | Composite | File system tree: files and folders treated uniformly via a shared interface | Composes objects into trees; client code ignores whether it's talking to a leaf or branch | ✅ Done |
| S4 | Decorator | Coffee order: dynamically stack Milk, Sugar, WhippedCream onto a base beverage | Add responsibilities at runtime without subclassing; shows the Open/Closed Principle | ✅ Done |
| S5 | Facade | Home theater: one `watch_movie()` call coordinates Projector, Amp, Lights, Blu-ray | Provides a simplified interface over a complex subsystem | ✅ Done |
| S6 | Flyweight | Text editor: shared Font objects; compare memory usage with vs without flyweight | Supports huge numbers of fine-grained objects by sharing intrinsic state | ✅ Done |
| S7 | Proxy | Caching image proxy: lazy-loads a slow resource and caches subsequent calls | Controls access to an object; enables lazy init, caching, logging, access control | ✅ Done |
| B1 | Chain of Responsibility | HTTP request pipeline: Auth → RateLimit → Sanitize → Handler | Decouples sender from receiver; builds composable middleware stacks | ✅ Done |
| B2 | Command | Text editor undo/redo: each edit is an encapsulated Command object | Encapsulates a request as an object; enables undo, queuing, logging, transactions | ✅ Done |
| B3 | Interpreter | Mini expression parser: evaluate `(3 + 5) * 2 - 1` from a token stream | Defines a grammar and an interpreter for a simple language | ✅ Done |
| B4 | Iterator | Binary tree with pre/in/post-order iterators via Python's iterator protocol | Sequential access without exposing internal representation | ✅ Done |
| B5 | Mediator | Air traffic control: planes communicate only through the ATC mediator | Reduces coupling by centralizing complex communications between objects | ✅ Done |
| B6 | Memento | Text editor state snapshots: save and restore arbitrary editor state | Captures and externalizes an object's internal state without violating encapsulation | ✅ Done |
| B7 | Observer | Stock price ticker: price changes push notifications to multiple subscriber widgets | One-to-many dependency; the foundation of event systems and reactive frameworks | ✅ Done |
| B8 | State | Vending machine: Idle → HasMoney → Dispensing → OutOfStock state transitions | Allows object to alter behavior when its internal state changes | ✅ Done |
| B9 | Strategy | Compression picker: swap zlib/gzip/no-compression strategy at runtime on the same data | Defines a family of algorithms and makes them interchangeable | ✅ Done |
| B10 | Template Method | Report generator: fixed skeleton, CSV/JSON/HTML subclasses fill in the steps | Defines the skeleton of an algorithm in a base class; subclasses fill in the details | ✅ Done |
| B11 | Visitor | Expression AST: nodes accept an Eval or PrettyPrint visitor without modification | Add new operations to object structures without changing the classes | ✅ Done |

---

## AI Providers

Direct API demos for major AI providers — auth, SDK basics, streaming, and unique features of each. Lives under `demos/ai_providers/`.

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Gemini API Streaming Chat | Multi-turn CLI chat with `gemini-2.5-flash-lite` (free tier) using the `google-genai` SDK; stream tokens live | Flash-lite is the free-tier default; streaming shows the real API surface | ✅ Done |
| 02 | Anthropic SDK Basics | Streaming chat + tool use with Claude via the official `anthropic` Python SDK | First-party SDK patterns; tool use is the most important Claude feature | ✅ Done |
| 03 | OpenAI SDK Basics | Streaming chat + JSON mode with `gpt-4o-mini` | Side-by-side contrast to demo 01/02; shows OpenAI's response_format API | 📋 Proposed |
| 04 | Provider Comparison | Same prompt sent to Claude + GPT + Gemini; print responses + latency side by side | Shows how to swap providers with a thin adapter; exposes output personality differences | 📋 Proposed |
| 05 | Embeddings Comparison | Run the same retrieval benchmark against OpenAI ada-002, Voyage, and Cohere embed | Embedding quality varies a lot by domain; shows how to evaluate before committing to a provider | 📋 Proposed |
| 06 | Ollama Local LLM Chat | Multi-turn CLI chat against a local model via the Ollama REST API; `num_ctx` and memory sizing | The no-key, local counterpart to the hosted-API demos | ✅ Done |

---

## Timeseries

| # | Name | Description | Why | Status |
|---|------|-------------|-----|--------|
| 01 | Prophet Forecasting | Fit Facebook Prophet to a seasonal dataset; decompose trend + seasonality + holidays | Prophet is the fastest path to an interpretable production forecast | 📋 Proposed |
| 02 | LSTM Forecasting | Build and train an LSTM to predict the next N steps of a univariate series | Foundational deep learning for sequences; teaches sliding-window input prep | 📋 Proposed |
| 03 | Anomaly Detection with LSTM Autoencoder | Reconstruct a time series; flag points with high reconstruction error as anomalies | Unsupervised anomaly detection is core to ops monitoring and IoT | 📋 Proposed |
| 04 | Temporal Fusion Transformer (TFT) | Train TFT via `pytorch-forecasting` on a multi-variate series with known future inputs | TFT is SOTA for tabular time series; shows attention-based temporal modeling | 📋 Proposed |
| 05 | ARIMA vs Neural Baseline Comparison | Fit ARIMA and compare point forecasts vs. an MLP on the same series | Grounding exercise: shows when classical methods still compete with deep learning | 📋 Proposed |
