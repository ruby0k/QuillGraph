<div align="center">

# 🪶 Quillgraph

**A council of AI writer-agents that turn your choices into a novel — one turn at a time.**

Quillgraph is a multi-agent interactive-storytelling engine built on **LangGraph** and **Google Gemini**.
Instead of a single model improvising in a loop, a pipeline of specialised agents — arc manager, state
master, narrator, editor and more — collaborate every turn, governed by a strongly-typed world model that
keeps the fiction logically consistent over hundreds of turns.

![Python](https://img.shields.io/badge/python-3.12+-blue.svg)
![LangGraph](https://img.shields.io/badge/built%20with-LangGraph-1c3c3c.svg)
![Gemini](https://img.shields.io/badge/LLM-Google%20Gemini-4285F4.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)

</div>

---
## ⚠️ Warning!
> 
> **Disclaimer — status & provenance.** This project is **outdated** and is no longer actively maintained.
> It was written for my **engineering (BEng) thesis**, and this repository is an **AI-assisted merge of two
> different versions** of that thesis project, consolidated into a single codebase. **AI was also used to help
> refactor the code into a more readable form.** It is shared for reference and as a companion to the thesis —
> expect rough edges, and treat it as a snapshot rather than a polished, production-ready library.

## What is it?

A large language model is a *probabilistic* engine: brilliant at prose, unreliable at rules. Ask one to run
a long interactive story and the cracks show within a dozen turns — it forgets the key it gave you, lets a
dead character speak again, teleports you to a room you never walked to, blurts raw stats into the narration
(*"the sword deals 1d8 damage"*), and waits passively instead of driving the plot.

Quillgraph treats storytelling as a **production pipeline that separates logic from prose**. A *deterministic*
core decides **what happens** — and enforces it with a typed world model and an irreversible state machine
(the dead stay dead, destroyed things stay destroyed, arcs never rewind). A *probabilistic* layer then decides
only **how it is described**. The two never mix, so the story stays both mechanically honest and beautifully
written.

The whole world — genre, tone, factions, characters, the protagonist — is declared in a `.env` file, so the
same engine runs grimdark fantasy, mecha war drama, cyberpunk noir, or slice-of-life romance without touching
the code.

> Quillgraph is the engine behind the BEng thesis *“Usage of Machine Learning in Application of Generative
> Storytelling”* (Illia Zakharov, Poznań University of Technology, 2026).

## The problems it solves

| Failure of a single-model storyteller | How Quillgraph fixes it |
|---|---|
| **Context drift / amnesia** — forgets facts as history grows | Typed `State` + an optional vector **knowledge base** retrieve only what's relevant each turn |
| **Hallucination** — invents items, revives the dead, breaks world rules | A deterministic **master** applies cause-and-effect; an **irreversible state machine** rejects impossible transitions |
| **The "teleportation" glitch** — characters appear where they never went | Explicit location/state tracking carried in the world model |
| **Logic–prose coupling ("HUD bleed")** — raw numbers leak into the story | The master emits *structured state only*; the **narrator** writes prose; the **editor** strips any mechanics that slip through |
| **Lack of agency** — passive chatbot waiting for input | An **arc manager** paces the story and an optional **auto player** drives the protagonist |

## How it works

Quillgraph implements the **full multi-agent "constellation"** from the thesis: hierarchical coordinators
spawn parallel sub-agents, a validator guards consistency, and the Game Master's *reasoning* is split from the
*committing* of state.

<p align="center">
  <img src="docs/architecture-diagram.png" alt="Quillgraph multi-agent data-flow diagram" width="620">
  <br>
  <em>The multi-agent data-flow diagram from the thesis.</em>
</p>

- **Coordinators + parallel sub-agents** — the World/Characters coordinators decide which locations and NPCs are
  active, then spawn a sub-agent per entity that run *concurrently*, giving every NPC independent agency.
- **State Validator** — checks the merged proposals for contradictions (an NPC in two places, the dead acting)
  and loops back to regenerate, with a capped retry so it can never hang.
- **Game Master → State Extractor** — the GM only *reasons and proposes*; a separate, deterministic extractor
  *commits* the change under the irreversible-state rules. Decision and mutation are cleanly separated.
- **Editor ⇄ Narrator** — the editor is a quality firewall that can bounce a draft back for a rewrite (also
  capped).

You can switch the swarm off (`SWARM_ENABLED=false`) for a faster, cheaper linear pipeline (`kb → master`).

The guiding principle, straight from the thesis:

> The **deterministic engine** dictates the *state* (what happened); the **probabilistic engine** dictates the
> *narrative* (how it is described).

So combat is resolved by real dice in Python, the master records the outcome as structured state, and only then
does the narrator dramatize it — it can never decide that a defeated enemy somehow keeps fighting.

## Features

- 🧩 **Full multi-agent constellation** — hierarchical World/Characters coordinators spawn **parallel** place
  and NPC sub-agents, a state validator guards consistency (with a capped retry loop), and the Game Master's
  reasoning is split from a deterministic state extractor. Toggle to a lean pipeline with one env var.
- 🔒 **Irreversible world state** — a typed Pydantic `State` plus ordered state machines (`STATE_ORDER`) reject
  impossible reversions, so continuity holds across a long story.
- 🎲 **Dice-resolved combat** — when a fight breaks out, the master hands it to a 5e-style battle simulator; the
  narrator then dramatizes the *actual* rolled outcome.
- 📖 **Novel mode** — tracks progress toward a target length, paces the arc through build → climax → resolution,
  and writes "The End" on its own.
- 🤖 **Autonomous mode** — let an auto player drive the protagonist and watch the story generate itself.
- 🧠 **Optional knowledge base** — plug in Chroma Cloud for long-term lore and continuity; runs perfectly fine
  without it.
- 💾 **Persistent sessions** — SQLite checkpointing resumes any session by `thread_id`.
- 📝 **Readable output** — every session is written to `stories/<id>.txt` as a real, chapterised novel; all LLM
  interactions are logged (redacted) to `logs/`.
- 🖥️ **Two front-ends** — a command-line client and a Streamlit web UI.

## Quickstart

**Requirements:** Python 3.12+ and a [Google Gemini API key](https://aistudio.google.com/app/apikey).

```bash
# 1. Clone
git clone https://github.com/<your-username>/quillgraph.git
cd quillgraph

# 2. Install (pip)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
#   …or with uv:  uv sync

# 3. Configure — copy the example and add your key
cp .env.example .env             # Windows: copy .env.example .env
#   edit .env and set GOOGLE_API_KEY=...

# 4. Play (CLI)
python main.py

# …or launch the web UI
streamlit run streamlit_app.py
```

Only `GOOGLE_API_KEY` is required — every other setting has a sensible default. The shipped `.env.example` is a
complete, playable mecha war drama you can run immediately, then reshape into your own story.

## CLI commands

| Command | Description |
|---|---|
| `/help` | Show the command list |
| `/quit`, `/exit` | Leave the game |
| `/thread <id>` | Switch to a saved session |
| `/reset` | Start a fresh session |
| `/auto on\|off` | Toggle autonomous mode |
| `/inject party\|location\|lore <text>` | Seed the knowledge base mid-game |

## Configuration

The entire world lives in `.env`. Highlights:

- **Models** — a `REASONING_MODEL`/`FAST_MODEL` tier split, with per-node overrides
  (`MASTER_MODEL`, `NARRATOR_TEMPERATURE`, …).
- **Story** — `STORY_GENRE`, `STORY_THEME`, `STORY_NARRATIVE_STYLE`, `WORLD_*`.
- **Cast** — `FACTIONS` and `CHARACTERS` are comma-separated lists; each name expands into its own block
  (`CHARACTER_JOKER_BACKSTORY`, `PLAYER_GOAL`, …).
- **Modes** — `AUTONOMOUS_MODE`, `NOVEL_ENABLE`, `CHECKPOINTER_ENABLED`.

## Project layout

```
quillgraph/
├── app.py                # LangGraph wiring + SQLite checkpointer
├── main.py               # CLI client
├── streamlit_app.py      # Web UI
├── Globals/              # State schema, enums, ordered state machine, prompts, models, config
├── Nodes/                # One module per agent (init, arc_manager, master, narrator, …)
├── Tools/                # dice, story-file I/O, logging, knowledge base
├── Mechanics/            # 5e battle simulator
└── docs/                 # architecture, configuration, knowledge-base, research-background
```

## License

[MIT](LICENSE)
