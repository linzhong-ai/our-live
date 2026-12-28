# Our Live · Local Brain-Inspired Long-Term Memory for AI Agents (v2.0.1)

[简体中文](README.md) | **English** | [Full Changelog](CHANGELOG.md)

> **Local, brain-inspired persistent memory for AI agents** — unified `~/.our-live/` home with a **Three-Axis Mind** (**① per-AI private experiences + read-only cross-AI peer awareness**, **② multi-AI co-authored Growth Mirror Portrait**, and **③ autonomous Self & Relationship Reflection Note**), powered by Ebbinghaus decay (`1.6×` emotional anchor boost), local CPU INT8 ONNX semantic + BM25 recall, and zero-cron high-watermark auto-sleep.
>
> Built natively for **[Antigravity](https://antigravity.google/)**, and powered by standard **MCP (stdio)** across **DeepSeek Harness (DSH)**, **Claude Code / Claude Desktop**, **OpenAI Codex**, **Cursor**, **Windsurf**, and **Cherry Studio** — your main LLM chats as usual while **all memory storage and semantic retrieval compute stay 100% on your local machine**.

---

## 📑 Table of Contents

- [🆕 What's New in `v2.0.0` (Compared to `v1.3.0`)](#whats-new)
- [🏆 Why Our Live? (Key Advantages)](#advantages)
- [🪄 Zero-Code Setup, Single-Codebase Multi-AI & Upgrade](#beginner-guide)
- [🌐 Three-Axis Storage Topology & Cross-Platform Config](#multi-platform)
- [✨ Architecture, Priority Gate & Math Model](#architecture)
- [💻 Manual CLI Installation](#manual-install)
- [🧰 Built-In 15 MCP Tools & 3 On-Demand Skills](#mcp-tools)
- [🎨 Customization & Parameter Tuning](#customization)
- [📁 Repository Structure & Privacy](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 What's New in `v2.0.0` (Compared to `v1.3.0`)

> Quick summary of how `v2.0.0` elevates `v1.3.0`. See the full history (`v1.0` → `v2.0.1`) in **[CHANGELOG.md](CHANGELOG.md)**.
>
> **🔧 `v2.0.1` Hardening Patch**: Adds cross-platform file locking + atomic `os.replace` writes for shared portraits, SHA256 integrity checks for ONNX model downloads, dependency upper bounds, and automatic `.upgrade_backups/` preservation of customized `AGENTS.md` / `config.py`.

| Area | `v1.3.0` (Previous) | `v2.0.0` (2nd-Gen Modular Architecture) | Why It's Better |
| :--- | :--- | :--- | :--- |
| **Three-Axis Companion Mind** | Only experiences (`memory.db`) & user portrait (`portrait.md`) | **Adds Autonomous "Self & Relationship Reflection Note"** (`agents/<id>/self_note.md` + `self_notes/` snapshots) | Lets each AI organically evolve its own positioning & honest sense of the relationship — slow emotional-anchor trigger, anti-performative, supports `keep_unchanged=True` |
| **Modular Server Refactor** | Monolithic 1,149-line `store.py` | **Decomposed into `store.py` + `peers.py` + `journals.py`** | Single-responsibility modules, shared immutable-snapshot engine, smaller & cleaner codebase |
| **Global Portrait Metadata Sync** | Per-agent local DB `meta` drifted on `last_portrait_author` | **Shared `~/.our-live/portrait_meta.json`** (with live snapshot-header fallback) | Every AI immediately sees the true latest portrait author & snapshot |
| **Anti-Nag Notification Gate** | Multiple watermarks could fire together | **Single-Priority Gate in `SessionStart`** (`sleep` > `portrait` > `self_reflection`) | At most 1 quiet maintenance hint per session — zero prompt fatigue |
| **Lean Tools & Rules** | 16 tools; 2,559-char `AGENTS.md` | **15 symmetric tools** (`read_portrait_snapshot` merged into `read_portrait`); **`AGENTS.md` trimmed `-55%` (~1,164 chars)** | Detailed procedures live in 3 zero-idle-cost `SKILL.md` files; cleaner tool selection for all models |

---

<a id="advantages"></a>
## 🏆 Why Our Live? (Key Advantages)

1. **🧭 Complete Three-Axis Brain**: **Experiences** (Ebbinghaus decay + Hebbian boost + `1.6×` Emotional Anchors) + **Shared Growth Mirror Album** (multi-AI signed perspectives of the user) + **Private Autonomous Self Note** (AI's own evolving reflection, never an external roleplay script).
2. **🤝 Per-AI Private Notebooks + Physical Read-Only Peer Awareness**: Unified `~/.our-live/` root where each AI writes only to `agents/<id>/` and reads sibling AIs via SQLite `mode=ro` + `PRAGMA query_only=ON` — seamless life continuity across tools with zero persona bleed.
3. **⚡ Local Storage & Local CPU Compute**: Your primary LLM runs as usual, while **all memory files (Markdown + SQLite) and semantic retrieval run locally on your CPU** — zero third-party memory cloud, zero extra Embedding API cost, single shared 23 MB INT8 ONNX model (`~1.5 ms` hot recall, `< 75 ms` startup hook).
4. **🌙 Zero-Cron Watermarks + Single-Priority Gate**: Zero brittle cron jobs, zero wasted offline runs, single-rewrite-proof portrait cascade, and at most one maintenance reminder per session.
5. **🛡️ Warm Yet Respectful Boundaries**: Anti-Stereotyping Principle (*memory is meant to catch you, never to box you in*), Scene Isolation, Anti-Barnum Grounding, and Anti-Performative Honesty.
6. **🔒 Total Transparency & Zero-Code AI Setup**: Plain Markdown + SQLite outside the repo in `~/.our-live/`; paste one prompt to let your AI install or upgrade cleanly.

---

<a id="beginner-guide"></a>
## 🪄 Zero-Code Setup, Single-Codebase Multi-AI & Upgrade

### Option 1: New User — Antigravity (Native Full Experience)

> Install `https://github.com/linzhong-ai/our-live` (`v2.0.0`) on my computer: clone the repo, run `python install.py` (add `--mirror modelscope` in mainland China) to deploy to Antigravity's global plugins folder and initialize `~/.our-live/`, verify all 9 checks in `tests/verify_our_live.py` pass without overwriting existing memories, and tell me how to verify after restarting.

### Option 2: Connect a 2nd AI Using One Single Runtime Codebase (No Duplicate Install!)

> I already installed `our-live v2.0.0` at `~/.gemini/config/plugins/our-live` with unified home `~/.our-live`. Reuse that exact `.venv` Python and `server/memory_mcp.py` to register stdio MCP server `our-live-memory`, setting `OUR_LIVE_HOME` to `~/.our-live`, `OUR_LIVE_AGENT_ID` to your unique slug (e.g., `deepseek-harness` / `claude-code` / `codex`), and `OUR_LIVE_AGENT_NAME` to your real display name. Load `rules/AGENTS.md` (and note the 3 skills in `skills/`); if there is no `SessionStart` hook, silently call `read_core_memory()` on Turn 1. Verify with `list_agents()` and `memory_stats()`.

### Option 3: Standalone Setup (Without Antigravity)

> Clone `https://github.com/linzhong-ai/our-live` to a permanent folder (e.g., `~/our-live`), run `python install.py --in-place --agent-id <id> --agent-name "<Display Name>"`, register the printed MCP config, load `rules/AGENTS.md`, and verify with `memory_stats()`.

### Option 4: Lossless Upgrade from `v1.0`–`v1.3` to `v2.0.0`

> Back up my existing memory data first, pull `https://github.com/linzhong-ai/our-live` (`v2.0.0`), run `python install.py` (or `--in-place`) to migrate losslessly to the modular `v2.0.0` architecture, and verify all 9 checks in `tests/verify_our_live.py`.

---

<a id="multi-platform"></a>
## 🌐 Three-Axis Storage Topology & Cross-Platform Config

```text
~/.our-live/
├── models/
│   └── bge-small-zh-v1.5/            # Single shared 23 MB offline INT8 ONNX model
├── portrait.md                        # [Axis 2] Shared Growth Mirror Album (about the user)
├── portrait_meta.json                 # Shared global latest author / timestamp sync
├── portraits/                         # Immutable signed snapshots across all AIs
└── agents/                            # [Axis 1 & 3] Per-AI R/W notebooks; RO to peers
    ├── gemini-antigravity/
    │   ├── agent.json
    │   ├── core_memory.md             # Own Core Cortex (2500-char soft limit)
    │   ├── memory.db                  # Own Working Hippocampus + Cold Archive (WAL)
    │   ├── self_note.md               # [Axis 3] Own autonomous Self Note (never shared with peers)
    │   └── self_notes/                # Immutable self-reflection history
    └── deepseek-harness/              # Independent sibling notebook, zero persona bleed
```

### Universal MCP Config (Reuse One Codebase; Change Only `OUR_LIVE_AGENT_ID` & `OUR_LIVE_AGENT_NAME`)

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
*(Windows: `C:\\path\\to\\our-live\\.venv\\Scripts\\python.exe` and `C:\\Users\\<user>\\.our-live`. Codex CLI uses TOML `[mcp_servers.our-live-memory]` in `~/.codex/config.toml`; for Codex Desktop, verify your client's MCP config path first.)*

---

<a id="architecture"></a>
## ✨ Architecture, Priority Gate & Math Model

```mermaid
flowchart LR
    subgraph Root["Unified Home ~/.our-live/"]
        Model["Shared Offline Model<br/>models/bge-small-zh-v1.5"]
        A["Agent A Private Dir<br/>core_memory + memory.db<br/>+ private self_note.md"]
        B["Agent B Private Dir<br/>core_memory + memory.db<br/>+ private self_note.md"]
        Portrait["Shared Growth Mirror Album<br/>portrait.md + portrait_meta.json<br/>+ portraits/ Archive"]
    end

    AG["Antigravity (Gemini)"] -->|"Read / Write"| A
    AG -.->|"SQLite mode=ro Peer Read<br/>(never reads peer self_note)"| B
    AG -->|"Co-Author User Portrait"| Portrait

    DSH["DeepSeek Harness / Claude / Codex"] -->|"Read / Write"| B
    DSH -.->|"SQLite mode=ro Peer Read<br/>(never reads peer self_note)"| A
    DSH -->|"Co-Author User Portrait"| Portrait
```

### Mathematical Model & Anti-Nag Gate

- **Memory Stability** ($I \in [1, 5]$, recall count $n$, emotional anchor $\gamma_{\text{anchor}} = 1.6$):
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
- **Retention Score** (after $t$ days, $+0.08 \cdot e^{-t/S}$ gentle boost for `anchor` memories):
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **Cross-AI Hybrid Recall Score**:
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$
- **Single-Rewrite-Proof Portrait Cascade**: $\Delta = 1 - \text{SequenceMatcher}(\text{old}, \text{new}) \ge 0.08$ increments effective core updates by at most `+1` per call.
- **Single-Priority Session Gate**: `SessionStart` surfaces at most **one** advisory per session (`sleep_due` > `portrait_due` > `self_reflection_due`).

---

<a id="manual-install"></a>
## 💻 Manual CLI Installation

Requires **Python 3.10+**.

```bash
git clone https://github.com/linzhong-ai/our-live.git
cd our-live

# Antigravity native install
python install.py

# Other MCP clients (auto-joins ~/.our-live & reuses shared ONNX model)
python install.py --in-place --agent-id deepseek-harness --agent-name "DeepSeek Harness"
```
*(In mainland China, append `--mirror modelscope`.)*

---

<a id="mcp-tools"></a>
## 🧰 Built-In 15 MCP Tools & 3 On-Demand Skills

| Tool | Access Scope | Description |
| :--- | :---: | :--- |
| `remember` | Self R/W | Store a working memory (`category="anchor"` `1.6×` boost), auto-deduplicate, return `sleep_status` |
| `recall_memory` | **Cross-AI** | Local CPU ONNX + BM25 recall; `scope="all"` searches self + all peers (strictly read-only on peers) |
| `list_memories` | Self / Peer / All | List memories sorted by live retention (`agent_id=""`, `"<peer_id>"`, or `"all"`) |
| `list_agents` | **Global RO** | List all AI notebooks under `~/.our-live/agents/`, access modes, counts, and last activity |
| `read_peer_memories` | **Peer RO** | Read-only peer browsing (recent highlights or named peer + optional `core_memory.md`; never exposes peer `self_note.md`) |
| `update_memory` | Self R/W | Overwrite an existing memory and refresh its vector |
| `forget_memory` | Self R/W | Archive to cold store by default, or delete with `hard_delete=True` |
| `read_core_memory` | Self + Peer Summary | Read own `core_memory.md` & `self_note.md`, run zero-token pruning, return all watermarks + peer highlights |
| `update_core_memory` | Self R/W | Overwrite own `core_memory.md` (2500-char soft limit) and advance portrait cascade by at most `+1` if diff ≥ 8% |
| `sleep_consolidate` | Self R/W | Dry-run or apply decay pruning and reset sleep watermark on `apply=True` |
| `read_portrait` | Shared RO | Read shared `portrait.md` + global `portrait_meta.json`; supports `include_history=True` and `snapshot_filename` |
| `update_portrait` | Shared Signed Write | Co-author a user-centric portrait page, archive immutable snapshot, and update `portrait_meta.json` |
| `read_self_note` | **Self Private** | Read own `self_note.md` & reflection watermark; supports `include_history=True` and `snapshot_filename` |
| `update_self_note` | **Self Autonomous** | Autonomously update own `self_note.md` + immutable snapshot (or pass `keep_unchanged=True` to reset counter) |
| `memory_stats` | Global Diagnostics | Inspect own stats, peer roster, and all three watermarks |

**3 Zero-Idle-Cost Skills**: `sleep-consolidate`, `user-portrait`, and `self-reflection`.

---

<a id="customization"></a>
## 🎨 Customization & Parameter Tuning

### 1. Zero-Code Environment Variables (`env` in MCP config)

| Variable | Default | Purpose |
| :--- | :---: | :--- |
| `OUR_LIVE_HOME` | `~/.our-live` | Unified multi-AI root directory |
| `OUR_LIVE_AGENT_ID` / `OUR_LIVE_AGENT_NAME` | `default` | Unique notebook ID & display/attribution name |
| `OUR_LIVE_PEER_SESSION_TOP_K` | `3` | Read-only peer highlights surfaced at startup (`0` disables) |
| `OUR_LIVE_INJECT_SELF_NOTE` | `1` | Lightly inject own `self_note.md` at `SessionStart` (`0` disables) |
| `OUR_LIVE_SELF_NOTE_SOFT_LIMIT` | `600` | Soft body character limit for `self_note.md` |
| `OUR_LIVE_SELF_REFLECTION_ANCHORS` | `3` | New emotional anchors required to trigger `self_reflection_due` |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | Soft character advisory for `core_memory.md` (`0` disables) |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | Half-life multiplier for `category="anchor"` memories |
| `OUR_LIVE_SLEEP_WRITES` / `_PROMOTE` / `_HIGH_WATERMARK` | `6` / `3` / `12` | Sleep watermark thresholds |
| `OUR_LIVE_PORTRAIT_CORE_UPDATES` / `_ANCHORS` / `_MIN_CHANGE_RATIO` | `3` / `4` / `0.08` | Portrait cascade thresholds |
| `OUR_LIVE_MODEL_DIR` / `OUR_LIVE_EMBEDDING_MODEL` | `~/.our-live/models/bge-small-zh-v1.5` | Custom local ONNX model folder & identifier |
| `OUR_LIVE_DATA_DIR` | *(unset)* | Optional override for isolated single-directory mode |

### 2. Algorithm Hyperparameters (`server/config.py`)

`BASE_STABILITY_DAYS` (`3.0`), `IMPORTANCE_STABILITY_FACTOR` (`0.8`), `ACCESS_STABILITY_FACTOR` (`0.5`), `FORGET_THRESHOLD` (`0.25`), `SESSION_TOP_K` (`6`), `HYBRID_ALPHA` (`0.75`), `SEMANTIC_NOISE_FLOOR` (`0.45`), `RECALL_MIN_SCORE` (`0.24`), `DUPLICATE_SIM_THRESHOLD` (`0.90`).

---

<a id="structure-privacy"></a>
## 📁 Repository Structure & Privacy

```text
our-live/
├── plugin.json                    # Antigravity plugin manifest (v2.0.0)
├── hooks.json                     # SessionStart lifecycle hook config
├── mcp_config.example.json        # v2.0.0 unified-home MCP config template
├── install.py                     # Cross-platform installer, shared model cache & lossless migrator
├── requirements.txt               # Minimal 5-package Python dependencies
├── CHANGELOG.md                   # Complete version changelog
├── data/
│   ├── core_memory.example.md     # Starter core memory template
│   ├── portrait.example.md        # Starter Growth Mirror Album template
│   └── self_note.example.md       # Starter autonomous Self & Relationship Note template
├── rules/
│   └── AGENTS.md                  # Lean 6-rule charter (~1,164 chars)
├── skills/
│   ├── sleep-consolidate/SKILL.md # Sleep replay consolidation workflow
│   ├── user-portrait/SKILL.md     # Multi-AI co-authored user portrait workflow
│   └── self-reflection/SKILL.md   # Autonomous self & relationship reflection workflow
├── server/
│   ├── config.py                  # ~/.our-live home, local_agent.json & all env vars
│   ├── decay.py                   # Pure-stdlib Ebbinghaus decay + Hebbian + anchor boost
│   ├── embedder.py                # Local CPU INT8 ONNX embedding engine
│   ├── scoring.py                 # Cross-AI hybrid ONNX semantic + BM25 ranking
│   ├── store.py                   # SQLite (WAL) core store & sleep watermark state machine
│   ├── peers.py                   # Strict read-only peer reader (mode=ro + query_only)
│   ├── journals.py                # Unified immutable-snapshot engine (Portrait + SelfNote + portrait_meta.json)
│   ├── session_hook.py            # Pure-stdlib sub-75ms hook with single-priority gate
│   └── memory_mcp.py              # Standard stdio MCP server (15 cohesive tools)
└── tests/
    └── verify_our_live.py         # 9-part end-to-end architecture & isolation test suite
```

### Privacy & Security
- Personal memories, portraits, and self-notes live outside the repository in `~/.our-live/`; `.gitignore` also excludes legacy `data/` real files, `mcp_config.json`, `local_agent.json`, `.upgrade_backups/`, and `.venv/`. Never commit personal memory data when forking.
- **Unencrypted by Design**: Files are stored as plain Markdown and SQLite for full transparency and direct editability (not encrypted at rest); rely on OS user isolation or full-disk encryption (BitLocker / FileVault) on shared machines.

### License
Released under the [MIT License](LICENSE). Contributions and PRs are welcome!
