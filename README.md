# code-demo-lab

Concise, self-contained demos of modern AI/ML models and techniques, written to learn a model by running it.

Each demo lives in its own folder with its own virtual environment and `requirements.txt`, runs end to end with no setup (no cloud, no API keys, no external hardware), and comes with a README that explains the model or technique at a practitioner level: the problem, the architecture, the trade-offs. First runs download model weights and sample data, typically under 1 GB per demo. Developed and tested on Apple Silicon (M2); PyTorch demos pick CUDA, then MPS, then CPU (`DEVICE=cpu|cuda|mps` overrides; the ONNX Runtime serving demo benchmarks on CPU by design).

**Exceptions**, marked in the index below:

- **Design patterns:** [`demos/oop/`](demos/oop/) holds the 23 classic design patterns, not AI/ML. Plain Python, no venv.
- **Ollama:** some agent demos run a local LLM through [Ollama](https://ollama.com); pull the model the demo names first (`ollama pull <model>`).
- **API keys:** a few demos call a hosted model and need a key (Anthropic or Gemini) in `.env`; copy `.env.example`.
- **Hugging Face token:** needed only for gated models; optional elsewhere (`HF_TOKEN` in `.env`).
- **Large downloads:** moondream2 (~3.7 GB) and FLUX (~24 GB; needs ~32 GB+ memory). Demos that download over 1 GB ask before downloading.
- **Model-written code:** two agent demos run code the model writes on your machine, without a sandbox.

---

## Quick start

```bash
git clone https://github.com/omergeiger/code-demo-lab.git
cd code-demo-lab/demos/vision/01_yolov8_detection
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
python detect.py
```

Every demo follows this pattern: `cd` into its folder, create a venv, install `requirements.txt`, run the script.

---

## Demo index

The last column marks the exceptions; blank means no setup. **Ollama** = local Ollama model · **Key** = API key · **HF** = Hugging Face token · **> 1 GB** = large download · **runs model code** = executes model-written code on your machine.

### Vision

| Demo | What it shows | Needs |
|---|---|---|
| [01 YOLOv8 detection](demos/vision/01_yolov8_detection/) | Single-stage object detection: boxes, labels, scores in one pass |  |
| [02 CLIP zero-shot](demos/vision/02_clip_zeroshot/) | Classify an image against labels you write at runtime |  |
| [03 SAM segmentation](demos/vision/03_sam_segmentation/) | Promptable segmentation from a point or a box |  |
| [04 Depth Anything v2](demos/vision/04_depth_anything/) | Monocular depth from a single RGB image |  |
| [05 SuperPoint + LightGlue](demos/vision/05_feature_matching/) | Keypoint matching across viewpoint and lighting changes |  |
| [06 moondream2 VQA](demos/vision/06_moondream_vqa/) | Free-form questions about an image with a small VLM | > 1 GB (~3.7 GB) |
| [07 CLIP linear probe (EuroSAT)](demos/vision/07_clip_finetune_eurosat/) | How much a linear head adds over zero-shot CLIP |  |

Landscape overview: [demos/vision/vision_overview.md](demos/vision/vision_overview.md).

### Image generation

| Demo | What it shows | Needs |
|---|---|---|
| [01 FLUX.1 schnell](demos/image_gen/01_flux_text_to_image/) | Text-to-image with `diffusers`, fully local | > 1 GB (~24 GB, 32 GB+ memory) |
| [05 AnimateDiff-Lightning](demos/image_gen/05_animatediff_text_to_video/) | Text-to-video: a 16-frame clip from a prompt, via temporal attention layers added to an image model | > 1 GB (~6 GB) |

### Audio

| Demo | What it shows | Needs |
|---|---|---|
| [01 Speech to text](demos/audio/01_speech_to_text/) | ASR with wav2vec2 and CTC decoding |  |

### NLP

| Demo | What it shows | Needs |
|---|---|---|
| [Common libraries](demos/nlp/common_libraries/) | Preprocessing (spaCy, NLTK) and classic text classification (scikit-learn) |  |

### Tabular

| Demo | What it shows | Needs |
|---|---|---|
| [01 XGBoost vs logistic regression](demos/tabular/01_xgboost_classification/) | Boosted trees on raw NaNs vs an imputed linear baseline (Titanic), CV and side-by-side importance |  |

### Agents

| Demo | What it shows | Needs |
|---|---|---|
| [01 RAG pipeline](demos/agents/01_rag_pipeline/) | Embed Wikipedia articles, retrieve with ChromaDB, answer from context | Ollama |
| [02 ReAct agent](demos/agents/02_react_agent/) | The ReAct loop with prompt-parsed tool calls, every step printed | Ollama |
| [02a ReAct, native tools](demos/agents/02a_react_agent_native_tools/) | The same agent with Ollama's structured tool calling | Ollama |
| [03 Function-calling agent](demos/agents/03_function_calling_agent/) | Claude's native tool-use API, parallel tool calls | Key (Anthropic) |
| [03a Code interpreter](demos/agents/03_function_calling_agent/03a_code_interpreter/) | Claude writes and runs Python, sees the output, corrects itself | Key (Anthropic), runs model code |
| [05 Multi-agent pipeline](demos/agents/05_multi_agent_pipeline/) | Researcher → Writer → Critic → revision, in plain Python | Ollama |
| [06 LangGraph agent](demos/agents/06_langgraph_agent/) | A self-correcting agent as a state graph | Ollama |
| [07 Pydantic AI](demos/agents/07_pydantic_ai_agent/) | Typed, validated extraction into a Pydantic model | Key (Anthropic) |
| [08 smolagents CodeAgent](demos/agents/08_smolagents_code_agent/) | An agent that writes pandas code to analyze a CSV | Ollama (HF with `--backend hf`), runs model code |
| [09 CrewAI crew](demos/agents/09_crewai_crew/) | Role-based crew with a sequential process | Ollama (Anthropic optional) |
| [09a CrewAI hierarchical](demos/agents/09_crewai_crew/09a_hierarchical/) | A manager LLM assigns the tasks at runtime | Ollama (Anthropic optional) |
| [13 Transformers inference](demos/agents/13_transformers_model/) | What LLM inference is at the library level: tokenize, generate, decode |  |
| [13a Raw PyTorch inference](demos/agents/13_transformers_model/13a_pytorch_raw/) | The same model with every `transformers` call replaced by PyTorch |  |

Several agent demos call the public Wikipedia API as a tool.

### AI providers

| Demo | What it shows | Needs |
|---|---|---|
| [01 Gemini API](demos/ai_providers/01_gemini_api/) | Streaming multi-turn chat with the `google-genai` SDK | Key (Gemini) |
| [02 Anthropic SDK basics](demos/ai_providers/02_anthropic_sdk_basics/) | Streaming chat, a tool-use loop and per-session cost | Key (Anthropic) |
| [06 Ollama local LLM](demos/ai_providers/06_ollama_local_llm/) | Chat with a local model over Ollama's REST API | Ollama |

Notes (not demos): [GitHub Copilot](demos/ai_providers/github-copilot/readme.MD), [Google AI Studio](demos/ai_providers/google_aistudio.md).

### Serving

| Demo | What it shows | Needs |
|---|---|---|
| [02 ONNX Runtime](demos/serving/02_onnx_runtime/) | Export to ONNX, run with ONNX Runtime, quantize to int8, benchmark |  |

Landscape and planned demos: [demos/serving/README.md](demos/serving/README.md).

### Reinforcement learning

| Demo | What it shows | Needs |
|---|---|---|
| [04 Multi-armed bandit](demos/rl/04_multi_armed_bandit/) | Epsilon-greedy vs UCB1 on a Bernoulli bandit |  |

Demo numbers follow the backlog in [docs/demo_ideas.md](docs/demo_ideas.md), so some domains start above 01.

---

## Vision gallery

<img src="demos/vision/01_yolov8_detection/output.jpg" width="400"> <img src="demos/vision/04_depth_anything/output.jpg" width="400">

<img src="demos/vision/03_sam_segmentation/output.jpg" width="800">

<img src="demos/vision/05_feature_matching/output.jpg" width="600">

<img src="demos/vision/02_clip_zeroshot/output.jpg" width="400"> <img src="demos/vision/07_clip_finetune_eurosat/output.jpg" width="400">

---

## Design patterns

[demos/oop/](demos/oop/) holds the 23 Gang of Four patterns in plain Python (standard library only, no venv needed). Each pattern has a minimal learning demo and a real-world demo.

```bash
python demos/oop/01_singleton/demo.py
python demos/oop/01_singleton/real_world_demo.py
```

Study aids: [patterns overview](demos/oop/README.md), [cheat sheet](demos/oop/PATTERNS_CHEATSHEET.md), a [self-check quiz](demos/oop/quiz.html) (open in a browser), and infographics per category (generated with Google Gemini) in the same folder.

---

## Build your own demos with Claude Code

The repo ships two [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skills in `.claude/skills/`:

- **`/create-demo`** - name a library, model or concept; it picks or registers the idea in `docs/demo_ideas.md`, writes the script, `requirements.txt` and README in this repo's format, builds the venv, runs it end to end and marks it done.
- **`/discuss-demo`** - an interactive walkthrough of any demo: code, design decisions, production generalization, alternatives and trade-offs, one topic at a time. At the end of a session it appends the key points to a `discussions.md` log in the demo's folder, so the next session picks up where the last one stopped. It adapts depth and style to a learner profile: it starts from a shipped [starter profile](.claude/skills/discuss-demo/profile.example.md) (a practitioner who learns by running a model and checking their own mental model), and records what it learns about you in `profile.md` next to it, which stays local (gitignored). Edit either to match how you learn.

  Example session logs: [PydanticAI](demos/agents/07_pydantic_ai_agent/discussions.md) (how structured output is enforced under the hood), [LangGraph](demos/agents/06_langgraph_agent/discussions.md) (a full code walkthrough and production generalization), and [CrewAI hierarchical](demos/agents/09_crewai_crew/09a_hierarchical/discussions.md) (a short one on the implicit manager agent).

Looking for what to build? [docs/demo_ideas.md](docs/demo_ideas.md) lists proposed demos per domain, with status: pick one, or add your own idea. `/create-demo` works from that list. Conventions for new demos are in [CLAUDE.md](CLAUDE.md); how to contribute one is in [CONTRIBUTING.md](CONTRIBUTING.md).

---

## How this repo is tested

Testing and fixing are done by an agent inside a framework a human set up. The human decides what gets fixed and what gets merged. Steps marked **[Human]** are human decisions; the full record, with reports and transcripts, is in [docs/testing/](docs/testing/).

### An example: Tabular 01, built with `/create-demo`

[Tabular 01: XGBoost vs logistic regression](demos/tabular/01_xgboost_classification/) wasn't written by hand. It came out of a `/create-demo` session, recorded as a test of the skill.

- **The user** was a separate agent playing a terse, senior ML practitioner. It never saw the skill's instructions. It opened vaguely ("something tabular"), picked an idea from the backlog, asked for a dataset with real missing values, and added a feature-importance table partway through.
- **The skill** showed the backlog and confirmed the plan before writing any files. It recorded the added request in the backlog, built the demo, ran it from a fresh venv and showed the output.
- **The demo** meets the format every new demo is expected to meet: a default input that works out of the box, a `--verbose` flag that shows the internals, a two-part README, and an entry in `docs/demo_ideas.md` and in this index.
- **The discussion** that followed with `/discuss-demo` is in the demo's [discussions.md](demos/tabular/01_xgboost_classification/discussions.md), labeled as a simulated session. In it, the skill corrected a wrong mental model ("XGBoost imputes NaN with the mean") using split thresholds from the demo's own trained model.

### The test-and-fix loop

1. **[Human]** Set the rules once:
   - `fix`, cut from `main`, is the only merge candidate, and the agent never merges
   - fixes are minimal
   - every round is re-tested on a new branch
   - the agent stops after each round
2. **[Human]** Approve, edit or drop the proposed fixes for the round.
3. **Fix round N:** one commit per approved item, tagged `rN-xx`, so each fix can be traced and reverted on its own.
4. **Re-test on `retest-rN`:** cut from `fix` and tested from a fresh clone.
   - A fixed baseline every round: code compiles, links resolve, no secrets, requirements match imports, the design-pattern scripts run, and the CPU demos run end to end.
   - Targeted checks for each fix.
   - New simulated-user sessions whenever a skill changed.
5. **Report and stop:** each fix marked verified or not, with its commit, plus new issues and the proposed next round.
6. **[Human]** Decide the next round, or stop and review `fix` for merging.

**So far:** one independent repo test, one skill test, and two loop rounds.

- **[Human]** Required testing against the GitHub copy only and approved each test plan. Decided to add Tabular 01 to `fix`. Approved all 10 round 1 fixes. Dropped one of the five proposed for round 2. Kept making the repo public for later.
- Round 1's re-test found that one of the agent's own fixes had landed on the wrong line.
- The simulated user caught the agent silently swapping an agreed baseline. That led to a new `/create-demo` rule: report every difference from the confirmed plan.
- Round 2 verified both and found nothing new.

**Limits:**

- The same model runs the skills, plays the user and grades the results, so a pass means "the instructions can be followed", not "a real user was happy".
- Testing ran on a CPU-only machine without API keys or Ollama. CUDA and MPS paths, and demos needing a GPU, a key or Ollama, were checked statically only.

---

## Structure

```
demos/<domain>/<NN>_<name>/   one demo: script, requirements.txt, README.md
                              (variants nest inside, e.g. 03a_code_interpreter/)
demos/oop/                    design patterns (the exception)
docs/demo_ideas.md            proposed and finished demos, per domain
docs/testing/                 test reports and transcripts from the test-and-fix loop
.claude/skills/               create-demo, discuss-demo
```

Domains: vision, image_gen, audio, nlp, tabular, agents, ai_providers, serving, rl.

## License

[MIT](LICENSE). Model weights, datasets and sample images downloaded by the demos keep their own licenses; check each demo's README.
