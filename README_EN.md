# Our Live · Local Brain-Inspired Long-Term Memory for AI Agents (v1.3.0)

[简体中文](README.md) | **English** | [Full Changelog](CHANGELOG.md)

> **Local, 100% offline, brain-inspired persistent memory** — unified `~/.our-live/` home with **per-AI private notebooks (own-write) + strict read-only cross-AI peer awareness**, Ebbinghaus forgetting curve, `1.6×` emotional anchor boost, offline INT8 ONNX semantic + BM25 hybrid retrieval, zero-cron high-watermark auto-sleep, and a **multi-AI co-authored Growth Mirror Portrait**.
>
> Built natively for **[Antigravity](https://antigravity.google/)**, and powered by standard **MCP (stdio)** across **DeepSeek Harness (DSH)**, **Claude Code / Claude Desktop**, **OpenAI Codex**, **Cursor**, **Windsurf**, and **Cherry Studio** — every AI keeps its own notebook without persona bleed while staying seamlessly aware of what you recently shared with other AIs.

---

## 📑 Table of Contents

- [🆕 What's New in `v1.3.0` (Compared to `v1.2.0`)](#whats-new)
- [🏆 Why Our Live? (Key Advantages)](#advantages)
- [🪄 Zero-Code Setup, Upgrade & Multi-AI Peer Awareness](#beginner-guide)
- [🌐 Multi-AI Private Notebooks & Cross-Platform Guide](#multi-platform)
- [✨ Unified Home Architecture, Isolation & Math Model](#architecture)
- [💻 Manual CLI Installation](#manual-install)
- [🧰 Built-In 14 MCP Tools & 2 Companion Skills](#mcp-tools)
- [🎨 Customization & Parameter Tuning](#customization)
- [📁 Repository Structure & Privacy](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 What's New in `v1.3.0` (Compared to `v1.2.0`)

> Quick summary of how `v1.3.0` improves upon `v1.2.0`. For the complete timeline (`v1.2.0` / `v1.1.0` / `v1.0.0`), see **[CHANGELOG.md](CHANGELOG.md)**.

| Area | `v1.2.0` (Previous) | `v1.3.0` (Current) | Why It's Better |
| :--- | :--- | :--- | :--- |
| **Multi-AI Storage Layout** | Defaulted to per-install `PLUGIN_ROOT/data`, causing fragmented DBs across installs or persona bleed if shared directly | **Unified `~/.our-live/` root + per-AI private notebooks (`agents/<agent_id>/`)** + shared model cache (`~/.our-live/models/`) | All AIs on one computer automatically share one home regardless of install path; 23 MB ONNX model downloaded once; zero write conflicts or persona bleed |
| **Cross-AI Peer Awareness** | Required manual shared path with mixed writes | **Physical Own-Write / Peer-Read isolation** (SQLite `mode=ro` + `PRAGMA query_only=ON`) + Top-3 read-only peer highlights surfaced in `SessionStart` & `read_core_memory()` | Switching from Antigravity to DeepSeek / Claude feels continuous without repeating context, while never impersonating peers or mutating their memories |
| **Cross-AI Recall & Tools** | 12 tools, single-DB recall only | **14 MCP tools**: adds `list_agents()` & `read_peer_memories()`; `recall_memory(scope="all")` searches self + all peers with `agent_name` & `read_only` tags | One semantic query searches across every AI notebook on your PC; fixed retention-first sorting so emotional anchors never get clipped by batch timestamps |
| **Growth Mirror Album Focus** | Occasional AI self-biography drift | **Explicit user-centric rule** (*portrait is about the USER in the AI's eyes, never an AI autobiography*), hosted centrally at `~/.our-live/portrait.md` + `portraits/` with `OUR_LIVE_AGENT_NAME` fallback | Multiple AIs co-author signed perspectives of you in one unified album |
| **Upgrade Experience** | — | **`install.py` auto-migrates legacy `data/` & models losslessly** (legacy files preserved) + auto-fallback for in-place code updates | Zero data loss upgrading from `v1.0`–`v1.2` |

---

<a id="advantages"></a>
## 🏆 Why Our Live? (Key Advantages)

1. **🤝 Own-Write Notebooks + Read-Only Cross-AI Companionship**: Every AI writes only to `~/.our-live/agents/<agent_id>/` and reads sibling AIs strictly in SQLite read-only mode — continuous life awareness across platforms with zero persona bleed or overwrite risk.
2. **🧠 Brain-Like Forgetting & Emotional Weighting**: Modified Ebbinghaus decay + Hebbian reinforcement + **`1.6×` Emotional Anchor boost** keeps meaningful reflections vivid while letting trivia archive cleanly.
3. **🪞 Multi-AI Co-Authored Growth Mirror Album**: Centralized at `~/.our-live/portrait.md` + `portraits/`, grounded in concrete memories (strict anti-Barnum rules) with mandatory AI attribution and immutable snapshots.
4. **⚡ 100% Offline & Millisecond Speed**: Pure-stdlib `SessionStart` hook runs in `< 70 ms`; single shared 23 MB INT8 ONNX model runs on CPU in **~1.5 ms** with `jieba` BM25 and cosine noise-floor cutoff.
5. **🌙 Zero-Cron Dual-Stage High-Watermark Triggers**: Zero-token local decay pruning + pressure-driven sleep consolidation + single-rewrite-proof portrait cascade.
6. **🛡️ Warm Yet Respectful Boundaries**: Anti-Stereotyping Principle, Scene Isolation, and Peer-Read Etiquette (know the context, never impersonate another AI).
7. **🔒 Total Local Privacy & Zero-Code Setup**: Plain Markdown + SQLite in `~/.our-live/`, zero cloud upload, prompt-driven AI installation.

---

<a id="beginner-guide"></a>
## 🪄 Zero-Code Setup, Upgrade & Multi-AI Peer Awareness

### Option 1: New User — Antigravity (Native Full Experience)

> Please install `https://github.com/linzhong-ai/our-live` on my computer:
> 1. Clone the repository and run `python install.py` (add `--mirror modelscope` if HuggingFace is slow) to deploy to Antigravity's plugins directory and initialize `~/.our-live` with my `gemini-antigravity` notebook;
> 2. Run `tests/verify_our_live.py` to confirm all checks pass without overwriting existing memories;
> 3. Tell me how to verify once installed.

### Option 2: Add a 2nd AI (DeepSeek Harness / Claude Code / Codex / Cursor) with Its Own Notebook + Read-Only Peer Awareness

> I already have `our-live v1.3.0` installed with unified home `~/.our-live` (code in `~/.gemini/config/plugins/our-live` or my custom folder). Please connect yourself with **your own private notebook** and **read-only peer awareness** of other AIs:
> 1. Reuse the existing `.venv` Python and `server/memory_mcp.py` to register stdio MCP server `our-live-memory`, setting `OUR_LIVE_HOME` to `~/.our-live`, `OUR_LIVE_AGENT_ID` to your unique slug (e.g., `deepseek-harness` / `claude-code` / `codex`), and `OUR_LIVE_AGENT_NAME` to your real display name;
> 2. Load `rules/AGENTS.md` (and note `skills/sleep-consolidate/SKILL.md` + `skills/user-portrait/SKILL.md`) into your global rules; if your platform has no `SessionStart` hook, add: *"At the start of every new conversation, silently call `read_core_memory()` to load your core memory and recent read-only peer highlights."*
> 3. Reload and call `list_agents()` and `read_peer_memories()` to confirm you see yourself (`read_write`) and sibling AIs (`read_only`).

### Option 3: Standalone Setup (Without Antigravity)

> Clone `https://github.com/linzhong-ai/our-live` to a permanent local folder (e.g., `~/our-live`), run `python install.py --in-place --agent-id <your-id> --agent-name "<Your Name>"`, register the printed MCP server config, load `rules/AGENTS.md`, and verify with `memory_stats()` and `list_agents()`.

### Option 4: Lossless Upgrade from `v1.0`–`v1.2` to `v1.3.0`

> Back up my existing `data/` folder, pull the latest `https://github.com/linzhong-ai/our-live`, re-run `python install.py` (or `--in-place --agent-id <id> --agent-name "<name>"`) to losslessly migrate existing memories, portraits, and model weights into `~/.our-live/`, and verify with `tests/verify_our_live.py`.

---

<a id="multi-platform"></a>
## 🌐 Multi-AI Private Notebooks & Cross-Platform Guide

```text
~/.our-live/
├── models/
│   └── bge-small-zh-v1.5/            # Single shared 23 MB offline ONNX model
├── portrait.md                        # Shared Growth Mirror Album latest page (about the user)
├── portraits/                         # Immutable signed archive across all AIs
│   ├── 2026-12-27_1838_Gemini-Antigravity.md
│   └── 2026-12-27_1916_DeepSeek-Harness.md
└── agents/                            # Per-AI private R/W notebooks; strictly read-only to peers
    ├── gemini-antigravity/            # agent.json + core_memory.md + memory.db
    └── deepseek-harness/              # agent.json + core_memory.md + memory.db
```

### Universal MCP Config (Only Change `OUR_LIVE_AGENT_ID` & `OUR_LIVE_AGENT_NAME` per AI)

**Standard JSON** (Antigravity, Claude, Cursor, Windsurf, Cline, Cherry Studio):

```json
{
  "mcpServers": {
    "our-live-memory": {
      "command": "/path/to/our-live/.venv/bin/python",
      "args": ["-X", "utf8", "/path/to/our-live/server/memory_mcp.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "OUR_LIVE_HOME": "/home/user/.our-live",
        "OUR_LIVE_AGENT_ID": "claude-code",
        "OUR_LIVE_AGENT_NAME": "Claude Code"
      }
    }
  }
}
```
*(On Windows, use `C:\\path\\to\\our-live\\.venv\\Scripts\\python.exe` and `C:\\Users\\<user>\\.our-live`.)*

**TOML** (OpenAI Codex CLI `~/.codex/config.toml`):

```toml
[mcp_servers.our-live-memory]
command = "C:/path/to/our-live/.venv/Scripts/python.exe"
args = ["-X", "utf8", "C:/path/to/our-live/server/memory_mcp.py"]

[mcp_servers.our-live-memory.env]
PYTHONIOENCODING = "utf-8"
OUR_LIVE_HOME = "C:/Users/<user>/.our-live"
OUR_LIVE_AGENT_ID = "codex"
OUR_LIVE_AGENT_NAME = "Codex"
```

---

<a id="architecture"></a>
## ✨ Unified Home Architecture, Isolation & Math Model

```mermaid
flowchart LR
    subgraph Root["Unified Home ~/.our-live/"]
        Model["Shared Offline Model<br/>models/bge-small-zh-v1.5<br/>(23MB INT8 ONNX)"]
        A["Agent A Notebook<br/>agents/gemini-antigravity/<br/>core_memory.md + memory.db"]
        B["Agent B Notebook<br/>agents/deepseek-harness/<br/>core_memory.md + memory.db"]
        Portrait["Shared Growth Mirror Album<br/>portrait.md + portraits/<br/>(Signed Immutable Archive)"]
    end

    AG["Antigravity (Gemini)"] -->|"Read / Write"| A
    AG -.->|"Strict Read-Only (SQLite mode=ro)"| B
    AG -->|"Co-Author Signed User Portrait"| Portrait

    DSH["DeepSeek Harness / Claude / Codex"] -->|"Read / Write"| B
    DSH -.->|"Strict Read-Only (SQLite mode=ro)"| A
    DSH -->|"Co-Author Signed User Portrait"| Portrait
```

### Mathematical Model

- **Memory Stability** (importance $I \in [1, 5]$, recall count $n$, emotional anchor multiplier $\gamma_{\text{anchor}} = 1.6$):
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
- **Retention Score** (after $t$ days, with $+0.08 \cdot e^{-t/S}$ boost for `anchor` memories):
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **Cross-AI Hybrid Recall Score** (cosine noise-floor cutoff `[0.45, 0.78] -> [0, 1]` + Okapi BM25):
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$
- **Single-Rewrite-Proof Portrait Cascade**:
  Each `update_core_memory` computes $\Delta = 1 - \text{SequenceMatcher}(\text{old}, \text{new})$; edits with $\Delta \ge 0.08$ increment `effective_core_updates` by **at most `+1`** per call.

---

<a id="manual-install"></a>
## 💻 Manual CLI Installation

Requires **Python 3.10+**.

```bash
git clone https://github.com/linzhong-ai/our-live.git
cd our-live

# Antigravity (deploys to ~/.gemini/config/plugins/our-live & links ~/.our-live)
python install.py

# Other MCP clients (assigns unique agent notebook under shared ~/.our-live)
python install.py --in-place --agent-id deepseek-harness --agent-name "DeepSeek Harness"
```
*(In mainland China, append `--mirror modelscope` for faster model download.)*

---

<a id="mcp-tools"></a>
## 🧰 Built-In 14 MCP Tools & 2 Companion Skills

| Tool | Access Scope | Description |
| :--- | :---: | :--- |
| `remember` | Self R/W | Store a working memory in your own notebook (`category="anchor"` `1.6×` boost), auto-deduplicate, return `sleep_status` |
| `recall_memory` | **Cross-AI** | Hybrid ONNX + BM25 recall; `scope="all"` searches self + all peers (tagged `is_self`/`read_only`; Hebbian boost only on self) |
| `list_memories` | Self / Peer / All | List memories sorted by live retention (supports `agent_id=""`, `"<peer_id>"`, or `"all"`) |
| `list_agents` | **Global RO** | List all AI notebooks under `~/.our-live/agents/`, access mode (`read_write` vs `read_only`), counts, and last activity |
| `read_peer_memories` | **Peer RO** | Read-only peer browsing: aggregated recent highlights across all peers or a named peer's diary + optional `core_memory.md` |
| `update_memory` | Self R/W | Overwrite an existing memory in your own notebook and refresh its vector |
| `forget_memory` | Self R/W | Archive to your cold store by default, or delete with `hard_delete=True` |
| `read_core_memory` | Self + Peer Highlights | Read own `core_memory.md`, run zero-token decay pruning, return watermarks + **recent read-only peer highlights** |
| `update_core_memory` | Self R/W | Overwrite own `core_memory.md` (2500-char soft advisory) and advance portrait cascade by at most `+1` if diff ≥ 8% |
| `sleep_consolidate` | Self R/W | Dry-run or apply decay pruning on own working pool and reset sleep watermark on `apply=True` |
| `read_portrait` | Shared RO | Read latest shared `~/.our-live/portrait.md` + optional full `portraits/` snapshot list |
| `update_portrait` | Shared Signed Write | Co-author a new **user-centric** portrait page with AI attribution (falls back to `OUR_LIVE_AGENT_NAME`), archiving an immutable snapshot |
| `read_portrait_snapshot` | Shared RO | Safely read any historical snapshot from `~/.our-live/portraits/` (path-traversal protected) |
| `memory_stats` | Global Diagnostics | Inspect own identity, memory stats, peer AI list, sleep pressure, and portrait cascade status |

Companion Skills: **`sleep-consolidate`** & **`user-portrait`**.

---

<a id="customization"></a>
## 🎨 Customization & Parameter Tuning

### 1. Zero-Code Environment Variables (`env` in MCP config)

| Variable | Default | Purpose |
| :--- | :---: | :--- |
| `OUR_LIVE_HOME` | `~/.our-live` | Unified root holding `agents/`, `models/`, `portrait.md`, and `portraits/` |
| `OUR_LIVE_AGENT_ID` | `default` | Unique notebook directory name for this AI (`gemini-antigravity`, `deepseek-harness`, `claude-code`, etc.) |
| `OUR_LIVE_AGENT_NAME` | same as `AGENT_ID` | Human-readable peer display name & default portrait author |
| `OUR_LIVE_PEER_SESSION_TOP_K` | `3` | Number of read-only peer highlights injected at startup / `read_core_memory()` (`0` disables auto-injection) |
| `OUR_LIVE_DATA_DIR` | *(unset)* | Optional override to run an AI in a standalone isolated single directory |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | Soft character advisory for `core_memory.md` (`0` disables) |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | Half-life multiplier for `category="anchor"` memories |
| `OUR_LIVE_SLEEP_WRITES` / `_PROMOTE` / `_HIGH_WATERMARK` | `6` / `3` / `12` | High-watermark sleep consolidation thresholds |
| `OUR_LIVE_PORTRAIT_CORE_UPDATES` / `_ANCHORS` / `_MIN_CHANGE_RATIO` | `3` / `4` / `0.08` | Single-rewrite-proof portrait cascade thresholds |
| `OUR_LIVE_MODEL_DIR` | `~/.our-live/models/bge-small-zh-v1.5` | Shared local ONNX model folder |
| `OUR_LIVE_EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | Model identifier (auto-disables Chinese BGE query prefix for English/multilingual models) |

### 2. Algorithm Hyperparameters (`server/config.py`)

`BASE_STABILITY_DAYS` (`3.0`), `IMPORTANCE_STABILITY_FACTOR` (`0.8`), `ACCESS_STABILITY_FACTOR` (`0.5`), `FORGET_THRESHOLD` (`0.25`), `SESSION_TOP_K` (`6`), `HYBRID_ALPHA` (`0.75`), `SEMANTIC_NOISE_FLOOR` (`0.45`), `RECALL_MIN_SCORE` (`0.24`), `DUPLICATE_SIM_THRESHOLD` (`0.90`).

---

<a id="structure-privacy"></a>
## 📁 Repository Structure & Privacy

```text
our-live/
├── plugin.json                    # Antigravity plugin manifest (v1.3.0)
├── hooks.json                     # SessionStart lifecycle hook config
├── mcp_config.example.json        # v1.3.0 unified-home MCP config template
├── install.py                     # Cross-platform installer, shared model cache & lossless migrator
├── requirements.txt               # Minimal 5-package Python dependencies
├── CHANGELOG.md                   # Complete version changelog
├── data/
│   ├── core_memory.example.md     # Starter core memory template
│   └── portrait.example.md        # Starter Growth Mirror Album template
├── rules/
│   └── AGENTS.md                  # Anti-stereotyping, scene-isolation, peer-read & portrait rules
├── skills/
│   ├── sleep-consolidate/SKILL.md # Sleep replay consolidation workflow
│   └── user-portrait/SKILL.md     # Multi-AI co-authored user portrait workflow
├── server/
│   ├── config.py                  # ~/.our-live home, local_agent.json & watermark env vars
│   ├── decay.py                   # Pure-stdlib Ebbinghaus decay + Hebbian + anchor boost
│   ├── embedder.py                # Offline INT8 ONNX embedding engine
│   ├── scoring.py                 # Cross-AI hybrid ONNX semantic + BM25 ranking
│   ├── store.py                   # SQLite (WAL R/W self + mode=ro peers) & portrait snapshots
│   ├── session_hook.py            # Pure-stdlib sub-70ms SessionStart injector (zero persona/portrait leak)
│   └── memory_mcp.py              # Standard stdio MCP server (14 tools, cross-platform)
└── tests/
    └── verify_our_live.py         # 8-part end-to-end test suite (incl. cross-AI read-only verification)
```

### Privacy & Security
- Personal memory data lives outside the repo in `~/.our-live/`; `.gitignore` also excludes legacy `data/` real files, `mcp_config.json`, `local_agent.json`, and `.venv/`. Never commit personal memories when forking.

### License
Released under the [MIT License](LICENSE). Contributions and PRs are welcome!
