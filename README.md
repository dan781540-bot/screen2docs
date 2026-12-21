# 🎬 Screen2Docs

**Turn silent screen recordings into clean, annotated, step-by-step Markdown guides in seconds.**

Stop wasting hours taking screenshots, drawing red arrows, and writing boilerplate SOPs / bug reproduction steps. Just record your screen silently — **Screen2Docs** detects settled UI states, understands your workflow with Vision AI, highlights clicked elements, and outputs ready-to-publish Markdown.

![Demo](docs/demo.gif)

## ✨ Features

- 🎯 **State-Settlement Frame Extraction:** Uses OpenCV to wait until scrolling and animations settle — zero blurry mid-transition screenshots.
- 🧠 **Workflow-Aware Vision AI:** Analyzes the full sequence of frames together, automatically dropping redundant steps.
- 🖍️ **Auto-Annotations:** Draws clean red highlight boxes and numbered step badges around relevant UI elements.
- 🔒 **100% Local or Cloud:** Works out of the box with **OpenAI** (`gpt-4o-mini`), **Gemini**, **OpenRouter**, or completely offline via **Ollama** (`qwen2.5vl`).
- 🌍 **Multilingual:** Generate docs in English, Russian, Spanish, German, or any language (`--lang`).

## 🚀 Quickstart

```bash
git clone https://github.com/yourusername/screen2docs.git
cd screen2docs
pip install -e .
```

### Option A: Cloud (Fast & Cheap with OpenAI / Gemini)

```bash
export OPENAI_API_KEY="sk-..."
screen2docs recording.mp4 -o ./my-guide --lang en
```

### Option B: 100% Local & Private (via Ollama)

```bash
ollama pull qwen2.5vl:7b

screen2docs recording.mp4 \
  --model qwen2.5vl:7b \
  --base-url http://localhost:11434/v1 \
  --lang en
```

## 🛠️ CLI Options

| Flag | Description | Default |
|------|-------------|---------|
| `-o, --output` | Output directory for `guide.md` and `assets/` | `./output_docs` |
| `-m, --model` | Vision LLM name | `gpt-4o-mini` |
| `-l, --lang` | Output language (`en`, `ru`, `es`, etc.) | `ru` |
| `-c, --context` | Optional hint (e.g. `"Setting up SSH keys"`) | `None` |
| `--no-annotate` | Disable red highlight boxes on screenshots | Annotated |
| `--base-url` | Custom OpenAI-compatible API endpoint | `None` |

## 📄 License

MIT
