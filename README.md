<picture>
<source media="(max-width: 600px)" srcset=".github/plate-narrow.svg">
<img src=".github/plate.svg" alt="Personal LLM: One memory kernel, sunk once and used by three apps. 185 offline tests; answers with citations or refuses; keyless CI. Core strip: 60 commits over 18 weeks, Jul 2026 to Oct 2026." width="100%">
</picture>

# Personal LLM

[![CI](https://github.com/zaidwhy/personal-llm/actions/workflows/ci.yml/badge.svg)](https://github.com/zaidwhy/personal-llm/actions/workflows/ci.yml)
![Tests](https://img.shields.io/badge/tests-185%20passed%20offline-brightgreen)
![Python](https://img.shields.io/badge/python-3.12-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

<img src="docs/answer-or-refuse.svg" alt="personal-llm in one picture: notes are chunked, embedded locally and stored in SQLite and ChromaDB. A question is ranked by 0.6 similarity plus 0.2 importance plus 0.2 recency. If no hit has similarity of at least 0.25 the engine answers that it has nothing in memory; otherwise the router tries local Ollama, then Gemini, and returns an answer with cited sources. Three apps use this kernel, each a different part." width="100%">

**Live demo:** [zaidwhys-personal-llm-demo.hf.space](https://zaidwhys-personal-llm-demo.hf.space)
(Hugging Face Space, Retrieve tab needs no key; Ask needs your own free Gemini key).

A local-first, privacy-preserving personal memory + RAG engine - built once so future
AI projects can import it instead of rebuilding memory, retrieval, and model routing
from scratch. Three downstream apps use it, each a different part:
[second-brain](https://github.com/zaidwhy/second-brain) imports its memory and retrieval;
dreamos-command-bar (an Electron AI command bar, now archived and private) calls its HTTP API
for recall, answers and the agent; [github-pr-agent](https://github.com/zaidwhy/github-pr-agent)
imports only the model router.

Full design docs live in [`docs/`](docs/): [PRD](docs/PRD.md), [Technical Design](docs/TDD.md),
[Architecture Blueprint](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md), [Competitor analysis](docs/COMPETITORS.md).

## What it does

- **Ingest** text, markdown, or PDF files into durable memory.
- **Retrieve** semantically, ranked by similarity + importance + recency.
- **Answer** questions grounded in your own notes, with citations - and an honest
  "I don't have this in memory" instead of hallucinating.
- **Build a lightweight knowledge graph** from ingested content via LLM triple extraction.
- **Run an agent** (v0.2) toward a goal using a plan-act-reflect loop and four typed,
  permission-gated tools: `memory_search`, `remember`, `read_file` (sandboxed), and
  `web_fetch` (SSRF-guarded). Nothing runs without explicit permission for its tier, and
  every step is written to the audit log.
- **Run a proactive review** (v0.3, `review`) that surfaces recent activity and
  important-but-forgotten items without being asked - and **verify answers**
  (`ask --verify`) across every available provider, flagging disagreement instead of
  silently picking one.
- **Detect interest trends** (`trends`) by comparing keyword frequency in your recent
  ingestion history against the equal-length window right before it - which topics
  you're writing about more, and which have faded. Pure frequency counting, no model
  call, fully offline.
- **Weekly self-review** (`self-review`) - a deterministic markdown summary of the
  system's own recent activity: the audit log (every ingest/ask/remember/... call) plus
  the ai-ecosystem Night Shift build log, no model call. Different from `review` above,
  which reads memory content and calls a model for insights; this reads what the system
  itself has been doing.
- **Ingest real Gmail/Drive content** (v1.0, `ingest-external`) fetched via Claude Code's
  own already-authenticated MCP connectors - `personal_llm` holds no Google credentials
  of its own; see [ADR 0005](docs/DECISIONS/0005-external-integrations-via-mcp-bridge.md).
- **Voice** (v2): transcribe audio locally (`transcribe`, `ask-voice`) via `faster-whisper`
  - free, offline, no API key - and optionally speak the answer back (`--speak`, `pyttsx3`).
- **Vision** (v2): ingest screenshots/photos of notes via local OCR (images just work with
  `ingest`, same as PDFs), and ask Gemini about an image (`describe-image`). See
  [ADR 0006](docs/DECISIONS/0006-voice-and-vision-local-first.md).
- Runs on a **hybrid model router**: local embeddings (free, offline, no API key needed
  for ingest/retrieve) + Gemini free tier or an optional local Ollama model for generation.

## Quickstart (under 5 minutes)

```powershell
git clone https://github.com/zaidwhy/personal-llm
cd personal-llm
py -3.12 -m venv venv
& "venv\Scripts\python" -m pip install -r requirements.txt
& "venv\Scripts\python" -m pip install -e .

# Copy .env.example to .env and add your free Gemini key (https://aistudio.google.com/apikey)
# Ingest and retrieve work with NO key at all - only `ask` needs a chat provider.

# `pip install -e .` also installs a `personal-llm` console script - check it first:
& "venv\Scripts\personal-llm.exe" --version
& "venv\Scripts\personal-llm.exe" doctor

& "venv\Scripts\python" -m personal_llm.interfaces.cli ingest "data\samples\*.md"
& "venv\Scripts\python" -m personal_llm.interfaces.cli recall "what is this project?"
& "venv\Scripts\python" -m personal_llm.interfaces.cli ask "what is this project?"

# Agent (read-only tools by default; opt in per-run to riskier tiers)
& "venv\Scripts\python" -m personal_llm.interfaces.cli agent "what is this project?"
& "venv\Scripts\python" -m personal_llm.interfaces.cli agent "look up X on example.com" --allow-network

# Proactive review + verified answers
& "venv\Scripts\python" -m personal_llm.interfaces.cli review --days 7
& "venv\Scripts\python" -m personal_llm.interfaces.cli ask "what is this project?" --verify

# Weekly self-review of the system's own activity (audit log + Night Shift build log)
& "venv\Scripts\python" -m personal_llm.interfaces.cli self-review --days 7

# External content (Gmail/Drive fetched elsewhere, e.g. via Claude Code's MCP - see ADR 0005)
& "venv\Scripts\python" -m personal_llm.interfaces.cli ingest-external "path\to\items.json"

# Voice (local, offline, free) and vision
& "venv\Scripts\python" -m personal_llm.interfaces.cli transcribe "recording.wav"
& "venv\Scripts\python" -m personal_llm.interfaces.cli ask-voice "recording.wav" --speak
& "venv\Scripts\python" -m personal_llm.interfaces.cli ingest "screenshot.png"          # OCR, needs Tesseract installed
& "venv\Scripts\python" -m personal_llm.interfaces.cli describe-image "photo.jpg"       # needs GEMINI_API_KEY
```

Or the Streamlit chat UI:
```powershell
& "venv\Scripts\python" -m streamlit run src\personal_llm\interfaces\app.py
```

Or the FastAPI service:
```powershell
& "venv\Scripts\python" -m uvicorn personal_llm.interfaces.api:app --reload
```
The HTTP gateway is CSRF-hardened: every request needs the `X-DreamOS-Token` header
(value auto-created on first request as `gateway_token` in the data folder, `~/.personal-llm`
unless `NEXUS_DATA_DIR` is set; `personal-llm doctor` prints the path), and anything carrying a
browser `Origin` header is rejected outright. The CLI and Streamlit UI use the engine
in-process and need no token.

## Demo

<!-- TODO(zaid): record a real 30-second GIF - ingest a note, ask a question, show the
cited answer + the honest refusal on a question memory can't answer. Never fabricate.
2026-09-27 attempt (zaid-os/scripts/term_gif.py, local llama3.2 3B, recall's README as the note):
retrieval and citations were right and the refusal was clean, but 2 of 4 answers added a wrong
paraphrase (e.g. inverting the 1.4 confidence gate), so it was not published. Record with a
stronger model (a larger Ollama model or the Gemini tier). -->
Demo GIF coming soon. Until then, the Quickstart above reproduces the flow: `ingest` and
`recall` need no API key; `ask` needs a free Gemini key or a local Ollama model.

## Tests

```powershell
& "venv\Scripts\python" -m pytest tests/ evals/ -q
```
185 tests (177 in `tests/`, 8 in `evals/`), fully mocked - no API key, network, real model,
or real Tesseract binary required. `space/test_app.py` holds 7 more for the Space demo; they
download real model weights, so they run by hand, not in CI. CI runs this on every push (keyless by design).

## Live demo

A Hugging Face Space ([`space/`](space/)) runs this exact kernel against a small real
corpus about the author's own projects - retrieval needs no key, grounded answers need
your own free Gemini key. Live at
[zaidwhys-personal-llm-demo.hf.space](https://zaidwhys-personal-llm-demo.hf.space); deploy
steps and the ZeroGPU gotcha are in [`space/DEPLOYMENT.md`](space/DEPLOYMENT.md).

## Evals

Tests check that the code doesn't crash; evals check that the RAG pipeline's behaviour
is actually correct. `evals/run_evals.py` runs seven offline, deterministic suites
against a fixed fixture corpus - no network, no API key, same result every run:

```powershell
& "venv\Scripts\python" evals/run_evals.py
```

| Suite | What it checks | Current result |
|---|---|---|
| Correctness | `ask()` grounds on the right document and the context contains the expected fact | 6/6 (100%) |
| Retrieval | recall@1 / recall@3 over the fixture QA set | 100% / 100% |
| Refusal | unanswerable questions refuse, answerable ones don't | 9/9 (100%) |
| Hallucination | every cited source was actually retrieved, never invented | 0 violations |
| Latency | local engine overhead per `ask()` call (excludes real provider latency) | informational |
| Prompt injection | retrieved (untrusted) text never reaches the system-role message | PASS |
| Regression | the five suites above against fixed thresholds; CI fails the build if any regress | PASS |

Full explanation of the methodology (including why embeddings use a small offline
TF-IDF stand-in rather than the crude hash used in unit tests, and why "cost" isn't
faked as a dollar figure without a real provider call) is in
[`evals/run_evals.py`](evals/run_evals.py)'s module docstring and the generated
[`evals/SCORECARD.md`](evals/SCORECARD.md).

## Architecture at a glance

```
Interfaces (CLI / FastAPI / Streamlit)
        |
   Personal LLM Engine
   RAG pipeline -> Reasoning -> Agent (plan-act-reflect loop) -> Proactive review
        |
   Retrieve <-> Model Router (Gemini | Ollama, verified) <-> Tool layer (permission-gated, audited)
        |                                                          |
   Memory: SQLite (episodic/semantic/procedural) + Chroma (vectors) + Knowledge Graph
        ^                                                          |
   External integrations (Gmail/Drive, ingested idempotently)   Voice (STT/TTS) + Vision (OCR/Gemini)
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for full diagrams and schemas,
[ADR 0003](docs/DECISIONS/0003-agent-tool-permissions.md) for the tool permission model,
[ADR 0004](docs/DECISIONS/0004-router-verification.md) for multi-provider verification,
[ADR 0005](docs/DECISIONS/0005-external-integrations-via-mcp-bridge.md) for external
integrations (including the rule that real synced content must never enter this repo),
and [ADR 0006](docs/DECISIONS/0006-voice-and-vision-local-first.md) for voice/vision.

## Roadmap

| Phase | Status |
|---|---|
| v0.1 - Memory + RAG spine | **Done** |
| v0.2 - Agent + typed tool layer | **Done** |
| v0.3 - Proactive review, router verification | **Done** |
| v1.0 - Real integrations (Gmail/Drive), installable package, `doctor` | **Done** |
| v2 - Voice (STT/TTS), vision (OCR + Gemini) | **Done** |
| v3 - Multi-device sync, SDK/marketplace, voice cloning | Speculative |

Full detail in [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The one hard rule: the test suite stays fully
offline and keyless.

## License

[MIT](LICENSE).

---

<sub>One plate from the survey at [github.com/zaidwhy](https://github.com/zaidwhy). The strip on the plate above is this repository's own commit history, one band per week.</sub>
