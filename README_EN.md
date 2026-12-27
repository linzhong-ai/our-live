# Our Live · Local Brain-Inspired Long-Term Memory for AI Agents (v1.1.0)

[简体中文](README.md) | **English** | [Full Changelog](CHANGELOG.md)

> **Local, 100% offline, brain-inspired persistent memory** — combining an Ebbinghaus forgetting curve, `1.6×` emotional anchor weighting, offline INT8 ONNX semantic + BM25 hybrid retrieval, and zero-cron high-watermark auto-sleep.
>
> Built natively for **[Antigravity](https://antigravity.google/)**, and powered by a standard **MCP (stdio)** backend (`server/memory_mcp.py`) so it works seamlessly with **Claude Code / Claude Desktop**, **OpenAI Codex / ChatGPT local MCP clients**, **DeepSeek local agents & harnesses (DeepSeek Harness, Cline, Roo Code, Cherry Studio, OpenClaw)**, **Cursor**, **Windsurf**, and more.

---

## 📑 Table of Contents

- [🆕 What's New in `v1.1.0` (Compared to `v1.0.0`)](#whats-new)
- [🏆 Why Our Live? (Key Advantages)](#advantages)
- [🪄 Zero-Code Setup & Upgrade: Let Your AI Agent Do It](#beginner-guide)
- [🌐 Multi-Platform Compatibility & Shared Brain](#multi-platform)
- [✨ Three-Layer Architecture & Math Model](#architecture)
- [💻 Manual CLI Installation](#manual-install)
- [🧰 Built-In MCP Tools & Sleep Skill](#mcp-tools)
- [🎨 Customization & Parameter Tuning](#customization)
- [📁 Repository Structure & Privacy](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 What's New in `v1.1.0` (Compared to `v1.0.0`)

> Quick summary of how `v1.1.0` improves upon `v1.0.0`. For the complete release timeline, see **[CHANGELOG.md](CHANGELOG.md)**.

| Area | `v1.0.0` (Previous) | `v1.1.0` (Current) | Why It's Better |
| :--- | :--- | :--- | :--- |
| **Emotional & Chat Weighting** | Casual reflections decayed at the same rate as work notes | **New Emotional Anchor (`category="anchor"`) with `1.6×` half-life boost** + rules prioritizing genuine resonance over routine chores | Meaningful conversations and shared values stay alive longer without being drowned out by coding chores |
| **Sleep Consolidation Trigger** | Manual trigger only; cron jobs pile up offline & break portability | **Zero-Cron Pure High-Watermark Auto-Sleep** (`writes ≥ 6` / `unreviewed promote ≥ 3` / `working ≥ 12`) + **zero-token automatic pruning** of decayed trivia | Triggers immediately during intense chats (no rigid calendar lock), zero wasted runs after weeks offline, portable everywhere |
| **Core Cortex Soft Limit** | Fixed `1200`-char soft advisory | **Relaxed to `2500` chars** + configurable via `OUR_LIVE_CORE_SOFT_LIMIT` (`0` disables advisory) | Roomier top-level profile without losing focus or wasting tokens (while `memory.db` remains unlimited) |
| **Cross-Platform Sleep Signal** | Hook or manual check only | `sleep_status` embedded across `SessionStart`, `remember`, `read_core_memory`, and `memory_stats` | DeepSeek Harness, Codex, Claude, and Cursor all get automatic high-watermark sleep awareness out of the box |
| **Upgrade Path** | — | **100% lossless automatic SQLite migration** | Existing `v1.0.0` users upgrade cleanly with zero memory loss |

---

<a id="advantages"></a>
## 🏆 Why Our Live? (Key Advantages)

Unlike cloud memory services or naive flat-file note dumpers, `our-live` solves 6 practical problems:

1. **🧠 Brain-Like Forgetting & Emotional Weighting**: Modified Ebbinghaus decay + Hebbian recall reinforcement + **`1.6×` Emotional Anchor boost** keeps important milestones and genuine reflections vivid while letting trivia sink cleanly to cold storage.
2. **⚡ 100% Local Offline & Millisecond Speed**: Pure-stdlib `SessionStart` hook injects context in `< 60 ms`; a 23 MB INT8 quantized ONNX model runs on CPU in **~1.5 ms** alongside `jieba` BM25 and cosine noise-floor truncation for accurate cross-word recall with zero false-positive clutter.
3. **🌙 Zero-Cron High-Watermark Auto-Sleep**: Because AI only "wakes up" during active sessions, rigid calendar cron jobs fail on offline periods and portability. `our-live` auto-archives decayed trivia locally at **zero LLM cost** and triggers sleep distillation purely on active memory pressure.
4. **🛡️ Warm Yet Respectful Boundaries**: Built-in **Anti-Stereotyping Principle** (*memory is meant to catch you, never to box you in*) + **Scene Isolation** (crisp and direct when debugging/coding, warm and natural during casual conversation).
5. **🌐 Cross-Platform MCP & Multi-AI Shared Brain**: Works across Antigravity, DeepSeek Harness, Codex, Claude Code, Cursor, Windsurf, and Cherry Studio — point `OUR_LIVE_DATA_DIR` to the same folder to share one brain across multiple AI tools.
6. **🔒 Total Local Privacy & Zero-Code Setup**: Plain Markdown + SQLite on your machine, zero cloud upload; even non-programmers can paste one prompt and watch their AI install it automatically.

---

<a id="beginner-guide"></a>
## 🪄 Zero-Code Setup & Upgrade: Let Your AI Agent Do It!

You **don't need to know Git, Python, or terminal commands** — copy the matching prompt below and send it to your AI agent.

### Option 1: New User — Antigravity (Native Full Experience)

> Please install the open-source local memory plugin `https://github.com/linzhong-ai/our-live` on my computer:
> 1. Clone the repository and run `python install.py` (use `--mirror modelscope` if HuggingFace is slow) to deploy it to Antigravity's global plugins directory;
> 2. Run the end-to-end self-test to verify everything passes, without overwriting any existing personal memory;
> 3. Let me know if any confirmation dialog appears, and tell me how to verify it once installed.

### Option 2: New User — Other AI Agents (Claude Code / Codex / Cursor / Windsurf / DeepSeek Harness / Cline / Cherry Studio)

> Please set up `https://github.com/linzhong-ai/our-live` as your local long-term memory system:
> 1. Clone the repository to a permanent local folder (e.g., `~/our-live`) and run `python install.py --in-place` (or add `--mirror modelscope` if HuggingFace is slow) to set up the virtualenv, download the ~23 MB offline ONNX model, and pass the verification script;
> 2. Register the printed `our-live-memory` MCP server configuration in your current platform/client;
> 3. Load `rules/AGENTS.md` into your system rules/instructions. If this platform does not support automatic `SessionStart` hooks, add this rule: *"At the start of every new conversation, silently call `read_core_memory()` and `list_memories(layer='working', limit=6)` to load context and check `sleep_status`."*
> 4. Call `memory_stats` once setup finishes and confirm everything is working.

### Option 3: Existing `v1.0.0` User — Lossless Upgrade to `v1.1.0`

> Please upgrade my local `our-live` installation from `https://github.com/linzhong-ai/our-live` to `v1.1.0`: back up my `data/core_memory.md` and `data/memory.db` first, pull the latest code and re-run `python install.py` (or `--in-place`), run `tests/verify_our_live.py`, and confirm my existing memories remain intact.

### 💡 3 Quick Tips When Collaborating with Your Agent
1. **Slow model download?** Tell your agent: *"Switch to `--mirror modelscope` (or HuggingFace) and retry."*
2. **Hit an error?** Copy the exact error message back to your agent and say: *"Fix this error and retry."*
3. **Verify it actually works:** Restart your AI app, open a **brand-new chat**, ask it to check `memory_stats` and remember a preference, then open **another new chat** and ask about it!

---

<a id="multi-platform"></a>
## 🌐 Multi-Platform Compatibility & Shared Brain

| Platform / Client | Integration Method | Support | Notes |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python install.py` (global plugin) | ⭐⭐⭐⭐⭐ Native | MCP + `<60ms` `SessionStart` hook + `AGENTS.md` + `sleep-consolidate` skill |
| **Claude Code / Claude Desktop** | Register `server/memory_mcp.py` via MCP + load `rules/AGENTS.md` into `CLAUDE.md` | ⭐⭐⭐⭐⭐ Full | `read_core_memory()` automatically performs zero-token pruning & reports `sleep_status` |
| **DeepSeek + Local Agent / Harness** (DeepSeek Harness, Cline, Roo Code, Cherry Studio, OpenClaw, etc.) | Add standard stdio MCP config + load `rules/AGENTS.md` into system prompt/rules | ⭐⭐⭐⭐⭐ Full | 100% local, zero cloud sync; hook-capable harnesses can wire `session_hook.py` directly |
| **OpenAI Codex CLI / Local-MCP ChatGPT Clients** | Add to `~/.codex/config.toml` or client MCP settings + `AGENTS.md` | ⭐⭐⭐⭐⭐ Full | Can share the exact same local `data/` folder with Antigravity |
| **Cursor / Windsurf** | Add `mcp_config.json` in MCP settings + import `rules/AGENTS.md` into Rules | ⭐⭐⭐⭐⭐ Full | Scene Isolation keeps coding tasks crisp and distraction-free |
| **Web-only ChatGPT / DeepSeek Web** | Browser sandboxes cannot spawn local stdio processes | ⚠️ Via Local Client | Use a local MCP client/harness (e.g., Cherry Studio, Codex, Claude Desktop), or paste `data/core_memory.md` into Custom Instructions |

### Universal MCP Config Examples (`install.py` prints your exact local paths)

**Standard JSON** (Claude Desktop, Cursor, Windsurf, Cline, Cherry Studio, most Agent Harnesses):

```json
{
  "mcpServers": {
    "our-live-memory": {
      "command": "/path/to/our-live/.venv/bin/python",
      "args": ["-X", "utf8", "/path/to/our-live/server/memory_mcp.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "OUR_LIVE_DATA_DIR": "/path/to/our-live/data"
      }
    }
  }
}
```
*(On Windows, set `command` to `C:\\path\\to\\our-live\\.venv\\Scripts\\python.exe`.)*

**TOML** (OpenAI Codex CLI `~/.codex/config.toml`):

```toml
[mcp_servers.our-live-memory]
command = "C:/path/to/our-live/.venv/Scripts/python.exe"
args = ["-X", "utf8", "C:/path/to/our-live/server/memory_mcp.py"]

[mcp_servers.our-live-memory.env]
PYTHONIOENCODING = "utf-8"
OUR_LIVE_DATA_DIR = "C:/path/to/our-live/data"
```

> **One-Line Auto-Recall + High-Watermark Sleep for Non-Hook Platforms:**
> Append this line alongside `rules/AGENTS.md` in your platform's System Prompt / Rules:
>
> `At the start of every new conversation, silently call read_core_memory() and list_memories(layer="working", limit=6) to load context; if sleep_status.sleep_due is true, gently suggest or run sleep consolidation during casual chat or a natural pause.`

---

<a id="architecture"></a>
## ✨ Three-Layer Architecture & Math Model

```mermaid
flowchart LR
    Start["New Conversation<br/>SessionStart Hook / read_core_memory<br/>(<60ms + Zero-Token Auto-Archive)"] --> Core["Layer 1: Core Cortex<br/>data/core_memory.md<br/>(2500-char Soft Limit)"]
    Start --> Working["Layer 2: Working Hippocampus<br/>data/memory.db (working)<br/>Unlimited · Top-6 by Retention"]
    Chat["On-Demand Recall & Write<br/>Standard MCP: our-live-memory"] --> Working
    Chat <-->|"Offline ONNX Semantic + BM25<br/>Hybrid Recall & Hebbian Boost"| Archive["Layer 3: Cold Archive<br/>data/memory.db (archive)<br/>(0 Idle Context Cost)"]
    Pressure["High-Watermark Pressure<br/>writes≥6 / promote≥3 / working≥12<br/>(Zero Cron · No Calendar Lock)"] --> Sleep["Sleep Consolidation<br/>sleep-consolidate"]
    Sleep -->|"Retention < 0.25 -> Archive"| Archive
    Sleep -->|"Distill Overwrite + Reset Watermark"| Core
```

### Mathematical Model

- **Memory Stability** (combining importance $I \in [1, 5]$, recall count $n$, and emotional anchor multiplier $\gamma_{\text{anchor}} = 1.6$):
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
- **Retention Score** (after $t$ days since last access, with gentle $+0.08 \cdot e^{-t/S}$ boost for `anchor` memories):
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **Hybrid Recall Score** (cosine noise-floor normalization `[0.45, 0.78] -> [0, 1]` + Okapi BM25):
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$

---

<a id="manual-install"></a>
## 💻 Manual CLI Installation

Requires **Python 3.10+**.

```bash
# 1. Clone the repository
git clone https://github.com/linzhong-ai/our-live.git
cd our-live

# 2A. For Antigravity (deploys to ~/.gemini/config/plugins/our-live)
python install.py

# 2B. For other MCP clients (installs in-place & prints ready-to-paste MCP config)
python install.py --in-place
```
*(In mainland China, append `--mirror modelscope` for faster model download.)*

---

<a id="mcp-tools"></a>
## 🧰 Built-In MCP Tools (`our-live-memory`)

| Tool | Description |
| :--- | :--- |
| `remember` | Store a new working memory (supports `category="anchor"` `1.6×` boost), auto-deduplicate (cos ≥ 0.90), and return live `sleep_status` |
| `recall_memory` | Hybrid ONNX semantic + BM25 recall across working & archive layers; triggers Hebbian boost (archived items reactivate after 2 recalls) |
| `list_memories` | Transparently inspect working/archived memories, live retention scores, and review state |
| `update_memory` | Overwrite an existing memory, refresh its vector, and clear its reviewed flag |
| `forget_memory` | Archive a memory to cold storage by default, or permanently delete with `hard_delete=True` |
| `read_core_memory` | Read `data/core_memory.md`, run zero-token decay pruning, and return `sleep_status` |
| `update_core_memory` | Overwrite `data/core_memory.md` (2500-char non-truncating soft advisory) |
| `sleep_consolidate` | Dry-run or apply decay pruning, list unreviewed promotion candidates, and reset high-watermark counters on `apply=True` |
| `memory_stats` | Inspect memory counts, soft-limit status, categories, and live high-watermark sleep pressure |

Companion Skill: **`sleep-consolidate`** — Run manually or whenever `sleep_status.sleep_due` is `true` at a natural pause.

---

<a id="customization"></a>
## 🎨 Customization & Parameter Tuning

Every algorithm hyperparameter, sleep watermark, interaction rule, and storage path is configurable:

### 1. Zero-Code Environment Variables (set in `mcp_config.json` -> `env`)

| Variable | Default | Purpose & Customization |
| :--- | :---: | :--- |
| `OUR_LIVE_DATA_DIR` | `<plugin>/data` | Custom directory for `core_memory.md` and `memory.db`. **Point multiple AI clients here to share one local brain (SQLite WAL safe)!** |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | Soft character advisory for `core_memory.md` (non-truncating; set `0` to disable) |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | Half-life multiplier for emotional anchor (`category="anchor"`) memories |
| `OUR_LIVE_SLEEP_WRITES` | `6` | New writes since last sleep that trigger `sleep_due = true` |
| `OUR_LIVE_SLEEP_PROMOTE` | `3` | Unreviewed high-importance / anchor candidates that trigger `sleep_due = true` |
| `OUR_LIVE_SLEEP_HIGH_WATERMARK` | `12` | Working-memory count (with recent writes) that triggers `sleep_due = true` |
| `OUR_LIVE_MODEL_DIR` | `data/bge-small-zh-v1.5` | Custom local ONNX model folder (e.g., `bge-small-en-v1.5` or multilingual ONNX models) |
| `OUR_LIVE_EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | Model identifier (auto-adds BGE Chinese query prefix only when name includes `bge-` and `zh`) |

### 2. Memory Curve & Retrieval Hyperparameters (`server/config.py`)

| Parameter | Default | Description | Tuning Suggestions |
| :--- | :---: | :--- | :--- |
| `BASE_STABILITY_DAYS` | `3.0` | Base half-life in days | Increase (`5.0–7.0`) for slower forgetting; lower (`1.5–2.0`) for tighter focus |
| `IMPORTANCE_STABILITY_FACTOR` | `0.8` | How strongly importance (1–5) stretches half-life | Higher values widen the gap between trivia and core milestones |
| `ACCESS_STABILITY_FACTOR` | `0.5` | Hebbian recall-count boost coefficient | Higher values keep frequently revisited topics fresh longer |
| `FORGET_THRESHOLD` | `0.25` | Retention threshold for auto-archiving | Raise (`0.35`) to archive earlier; lower (`0.15`) to keep items in working pool longer |
| `SESSION_TOP_K` | `6` | Working memories auto-injected per new session | Raise (`8–10`) for many parallel threads; lower (`3–4`) for minimal startup tokens |
| `HYBRID_ALPHA` | `0.75` | Semantic weight vs. BM25 lexical weight | Keep `0.75` for cross-word recall; lower (`0.60`) for heavy code/jargon exact matches |
| `SEMANTIC_NOISE_FLOOR` | `0.45` | Cosine similarity noise-floor cutoff | Lower (`0.42`) if recall feels strict; raise (`0.48`) to tighten false-positive blocking |
| `RECALL_MIN_SCORE` | `0.24` | Final combined score threshold | Lower for broader recall, higher for stricter precision |
| `DUPLICATE_SIM_THRESHOLD` | `0.90` | Cosine threshold for in-place deduplication | Memories above this similarity merge/update instead of duplicating |

### 3. Personalizing Interaction Style & Core Profile

- **Customize AI Personality & Boundaries**: Edit `rules/AGENTS.md` directly — tune tone, scene-isolation strictness, emotional anchor rules, or ask-before-saving preferences.
- **Edit Your Core Cortex Directly**: Open `data/core_memory.md` in any editor anytime; changes take effect in `< 60 ms` on your next session.

---

<a id="structure-privacy"></a>
## 📁 Repository Structure & Privacy

```text
our-live/
├── plugin.json                    # Antigravity plugin manifest (v1.1.0)
├── hooks.json                     # SessionStart lifecycle hook config
├── mcp_config.example.json        # MCP config template (install.py generates local mcp_config.json)
├── install.py                     # Cross-platform one-command installer & model fetcher
├── requirements.txt               # Minimal 5-package Python dependencies
├── CHANGELOG.md                   # Complete version changelog
├── data/
│   └── core_memory.example.md     # Starter core memory template (real data is gitignored)
├── rules/
│   └── AGENTS.md                  # Anti-stereotyping, scene-isolation & emotional anchor rules
├── skills/
│   └── sleep-consolidate/
│       └── SKILL.md               # Sleep replay consolidation workflow
├── server/
│   ├── config.py                  # Paths, hyperparameters & high-watermark env vars
│   ├── decay.py                   # Pure-stdlib Ebbinghaus decay + Hebbian + emotional anchor boost
│   ├── embedder.py                # Offline INT8 ONNX embedding engine
│   ├── scoring.py                 # Hybrid ONNX semantic + BM25 ranking
│   ├── store.py                   # SQLite (WAL) store, zero-token pruning & high-watermark state
│   ├── session_hook.py            # Pure-stdlib sub-60ms SessionStart injector
│   └── memory_mcp.py              # Standard stdio MCP server (cross-platform)
└── tests/
    └── verify_our_live.py         # End-to-end latency, recall, anchor & watermark tests
```

### Privacy & Security
- `.gitignore` excludes `data/core_memory.md`, `data/memory.db*`, `data/bge-small-zh-v1.5/`, `mcp_config.json`, and `.venv/` by default.
- If you fork this repository, **never commit your personal `data/core_memory.md` or `data/memory.db`** to a public repository.

### License
Released under the [MIT License](LICENSE). Contributions and PRs are welcome!
