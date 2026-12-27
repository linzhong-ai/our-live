# Our Live · Local Brain-Inspired Long-Term Memory for AI Agents (v1.2.0)

[简体中文](README.md) | **English** | [Full Changelog](CHANGELOG.md)

> **Local, 100% offline, brain-inspired persistent memory** — combining an Ebbinghaus forgetting curve, `1.6×` emotional anchor weighting, offline INT8 ONNX semantic + BM25 hybrid retrieval, zero-cron high-watermark auto-sleep, and a **multi-AI co-authored Growth Mirror Portrait**.
>
> Built natively for **[Antigravity](https://antigravity.google/)**, and powered by a standard **MCP (stdio)** backend (`server/memory_mcp.py`) with SQLite WAL concurrency so it works seamlessly across **DeepSeek Harness (DSH)**, **Claude Code / Claude Desktop**, **OpenAI Codex**, **Cursor**, **Windsurf**, **Cherry Studio**, and more — letting multiple AI agents on one machine **share the exact same local brain**.

---

## 📑 Table of Contents

- [🆕 What's New in `v1.2.0` (Compared to `v1.1.0`)](#whats-new)
- [🏆 Why Our Live? (Key Advantages)](#advantages)
- [🪄 Zero-Code Setup, Upgrade & Multi-AI Sharing](#beginner-guide)
- [🌐 Multi-Platform Compatibility & Shared Brain Guide](#multi-platform)
- [✨ Three-Layer Architecture, Cascade Trigger & Math Model](#architecture)
- [💻 Manual CLI Installation](#manual-install)
- [🧰 Built-In 12 MCP Tools & 2 Companion Skills](#mcp-tools)
- [🎨 Customization & Parameter Tuning](#customization)
- [📁 Repository Structure & Privacy](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 What's New in `v1.2.0` (Compared to `v1.1.0`)

> Quick summary of how `v1.2.0` improves upon `v1.1.0`. For the complete release timeline (including `v1.1.0` and `v1.0.0`), see **[CHANGELOG.md](CHANGELOG.md)**.

| Area | `v1.1.0` (Previous) | `v1.2.0` (Current) | Why It's Better |
| :--- | :--- | :--- | :--- |
| **User Growth Portrait** | Only factual `core_memory.md` index; no warm reflective portrait | **New Multi-AI Co-Authored "Growth Mirror Album"** (`data/portrait.md` + immutable archive `data/portraits/`) | Captures how different AI companions genuinely see you over time — grounded in real shared moments (strict anti-Barnum rules, zero clichés) |
| **Multi-AI Attribution** | Shared memory had no per-model authorship trail | **Mandatory real AI `author` attribution + immutable snapshots** (e.g., `Gemini (Antigravity)`, `DeepSeek Harness`, `Claude Code`) | Browse `data/portraits/` anytime to compare multiple AI perspectives side by side without ever overwriting history |
| **Portrait Trigger Logic** | — | **Single-rewrite-proof cascade trigger** (`>= 8%` diff counts at most `+1` round; triggers at `>= 3` substantive core updates, or `>= 4` new emotional anchors + `>= 1` core update) | Never fires repeatedly from a single large edit, needs zero cron jobs or calendar locks, and tracks genuine growth |
| **Idle Context Cost** | `SessionStart` injected core memory + Top-6 working items | **`SessionStart` NEVER injects `portrait.md` body** — only a light advisory when `portrait_due = true` | Zero extra tokens and zero distraction during coding/debugging; opens only during casual pauses or on demand |
| **MCP Tools & Privacy** | 9 MCP tools | **12 MCP tools** (adds `read_portrait`, `update_portrait`, `read_portrait_snapshot`) + `user-portrait` skill + default `.gitignore` protection | Path-traversal safe, transparent Markdown, and 100% lossless migration from `v1.0.0` / `v1.1.0` |

---

<a id="advantages"></a>
## 🏆 Why Our Live? (Key Advantages)

Unlike cloud memory services or naive flat-file note dumpers, `our-live` solves 7 practical problems:

1. **🧠 Brain-Like Forgetting & Emotional Weighting**: Modified Ebbinghaus decay + Hebbian recall reinforcement + **`1.6×` Emotional Anchor boost** keeps important milestones and genuine reflections vivid while letting trivia sink cleanly to cold storage.
2. **🪞 Multi-AI Co-Authored Growth Mirror Album**: Turns multi-platform memory sharing into a real superpower — Antigravity, DeepSeek Harness, Claude Code, and Codex can co-author signed pages of how they see your evolution, breaking single-model blind spots while preserving every historical page forever.
3. **⚡ 100% Local Offline & Millisecond Speed**: Pure-stdlib `SessionStart` hook injects context in `< 60 ms`; a 23 MB INT8 quantized ONNX model runs on CPU in **~1.5 ms** alongside `jieba` BM25 and cosine noise-floor truncation for accurate cross-word recall with zero false-positive clutter.
4. **🌙 Zero-Cron Dual-Stage High-Watermark Triggers**: No brittle calendar cron jobs — expired trivia archives locally at **zero LLM cost**; working-memory pressure triggers **sleep consolidation**, and accumulated substantive core-memory evolution cascades into **portrait updates**.
5. **🛡️ Warm Yet Respectful Boundaries**: Built-in **Anti-Stereotyping Principle** (*memory is meant to catch you, never to box you in*), **Scene Isolation** (crisp when coding/debugging, warm when chatting), and **Anti-Barnum Grounding** (concrete memories only).
6. **🌐 Install Once, Share One Brain Everywhere**: Standard MCP (stdio) + SQLite WAL concurrency lets all your local AI clients share the exact same `.venv`, ONNX model, and `data/` directory simultaneously.
7. **🔒 Total Local Privacy & Zero-Code Setup**: Plain Markdown + SQLite on your machine, zero cloud upload; even non-programmers can paste one prompt and let their AI handle setup automatically.

---

<a id="beginner-guide"></a>
## 🪄 Zero-Code Setup, Upgrade & Multi-AI Sharing

You **don't need to know Git, Python, or terminal commands** — copy the matching prompt below and send it to your AI agent.

### Option 1: New User — Antigravity (Native Full Experience)

> Please install the open-source local memory plugin `https://github.com/linzhong-ai/our-live` on my computer:
> 1. Clone the repository and run `python install.py` (use `--mirror modelscope` if HuggingFace is slow) to deploy it to Antigravity's global plugins directory;
> 2. Run the end-to-end self-test to verify everything passes, without overwriting any existing personal memory;
> 3. Let me know if any confirmation dialog appears, and tell me how to verify it once installed.

### Option 2: Already Installed in One AI? Connect a 2nd AI (DeepSeek Harness / Claude Code / Codex / Cursor) to Share the SAME Brain!

> **Golden Rule: Do NOT reinstall or create a second database!** Send this prompt to your 2nd AI agent so it mounts your existing installation directly:

> I already have `our-live` installed at `~/.gemini/config/plugins/our-live` (or your custom folder). Please connect yourself to this **exact same local memory & Growth Mirror Album** without reinstalling dependencies or overwriting anything in `data/`:
> 1. Read `mcp_config.json` in that folder and register the `our-live-memory` stdio MCP server in your current platform configuration, keeping `OUR_LIVE_DATA_DIR` pointed to the same `data` directory;
> 2. Load `rules/AGENTS.md` (and note `skills/sleep-consolidate/SKILL.md` + `skills/user-portrait/SKILL.md`) into your global rules / system instructions;
> 3. If this platform lacks an automatic `SessionStart` hook, append this rule: *"At the start of every new conversation, silently call `read_core_memory()` and `list_memories(layer='working', limit=6)`, respect `sleep_status` and `portrait_status`, and always sign your real model & platform name when calling `update_portrait`."*
> 4. Reload and call `memory_stats()` to verify you can read my existing memories.

### Option 3: Standalone Setup for Other AI Agents (Without Antigravity)

> Please set up `https://github.com/linzhong-ai/our-live` as your local long-term memory system:
> 1. Clone the repository to a permanent local folder (e.g., `~/our-live`) and run `python install.py --in-place` (add `--mirror modelscope` if HuggingFace is slow) to create the virtualenv, download the ~23 MB offline ONNX model, and pass the verification script;
> 2. Register the printed `our-live-memory` MCP server configuration in your current platform/client;
> 3. Load `rules/AGENTS.md` and note `skills/` in your rules. If this platform does not support automatic `SessionStart` hooks, add: *"At the start of every new conversation, silently call `read_core_memory()` and `list_memories(layer='working', limit=6)`."*
> 4. Call `memory_stats` once setup finishes and confirm everything is working.

### Option 4: Existing `v1.0.0` / `v1.1.0` User — Lossless Upgrade to `v1.2.0`

> Please upgrade my local `our-live` installation from `https://github.com/linzhong-ai/our-live` to `v1.2.0`: back up `data/core_memory.md`, `data/memory.db` (and `data/portrait.md` if present) first, pull the latest code and re-run `python install.py` (or `--in-place`), run `tests/verify_our_live.py`, and confirm my existing memories remain intact.

### 💡 3 Quick Tips When Collaborating with Your Agent
1. **Slow model download?** Tell your agent: *"Switch to `--mirror modelscope` (or HuggingFace) and retry."*
2. **Hit an error?** Copy the exact error message back to your agent and say: *"Fix this error and retry."*
3. **Verify multi-AI sync:** Save a memory in AI #1, then open AI #2 and ask about it — if AI #2 remembers immediately, your shared brain is live!

---

<a id="multi-platform"></a>
## 🌐 Multi-Platform Compatibility & Shared Brain Guide

### How Multi-AI Memory Sharing Works (Install Once, Mount Everywhere)

`our-live` runs over standard **stdio MCP** backed by **SQLite WAL mode (`busy_timeout=5000ms`)**:
- **Single Installation**: Install once (e.g., `~/.gemini/config/plugins/our-live` or `~/our-live`) — every other AI platform simply points to the same `.venv` Python, `server/memory_mcp.py`, and `OUR_LIVE_DATA_DIR`.
- **Safe Concurrent Access**: Running Antigravity and DeepSeek Harness (or Claude Code / Codex) side by side is safe thanks to SQLite WAL journaling.
- **Per-AI Authorship in the Growth Mirror Album**: Each AI signs its real model & platform name (`author`) when updating `portrait.md`, leaving immutable history pages in `data/portraits/`.
- **Avoid Conflicting Built-In Memory Plugins**: If another platform already runs a legacy built-in memory plugin, consider disabling the legacy one so all long-term state stays unified in `our-live`.

| Platform / Client | Integration Method | Support | Notes |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python install.py` (global plugin) | ⭐⭐⭐⭐⭐ Native | MCP + `<60ms` `SessionStart` hook + `AGENTS.md` + `sleep-consolidate` & `user-portrait` skills |
| **DeepSeek Harness (DSH)** | Register the existing `our-live-memory` stdio server via DSH MCP settings (`@deepseek-ai/dsh-mcp-manager`) + load `rules/AGENTS.md` into instructions/persona rules | ⭐⭐⭐⭐⭐ Full | Zero duplicate install; shares live memories & co-authors portraits with Antigravity |
| **Claude Code / Claude Desktop** | Register `server/memory_mcp.py` via MCP + load `rules/AGENTS.md` into `CLAUDE.md` | ⭐⭐⭐⭐⭐ Full | `read_core_memory()` runs zero-token pruning & reports both watermarks |
| **OpenAI Codex CLI / Local-MCP Clients** | Add to `~/.codex/config.toml` + `AGENTS.md` | ⭐⭐⭐⭐⭐ Full | Shares the exact same `data/` folder safely |
| **Cursor / Windsurf / Cline / Cherry Studio** | Add `mcp_config.json` in MCP settings + import `rules/AGENTS.md` into Rules | ⭐⭐⭐⭐⭐ Full | Scene Isolation keeps coding tasks crisp and distraction-free |
| **Web-only ChatGPT / DeepSeek Web** | Browser sandboxes cannot spawn local stdio processes | ⚠️ Via Local Client | Use DSH, Cherry Studio, Codex, or Claude Desktop — or paste `data/core_memory.md` into Custom Instructions |

### Universal MCP Config Examples (`install.py` prints your exact local paths)

**Standard JSON** (DSH, Claude Desktop, Cursor, Windsurf, Cline, Cherry Studio):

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

> **One-Line Auto-Recall + Dual Watermark Rule for Non-Hook Platforms:**
> Append this alongside `rules/AGENTS.md` in your platform's System Prompt / Rules:
>
> `At the start of every new conversation, silently call read_core_memory() and list_memories(layer="working", limit=6); if sleep_status.sleep_due or portrait_status.portrait_due is true, never interrupt coding/debugging — wait for casual chat or a natural pause, and always sign your real model & platform name when calling update_portrait.`

---

<a id="architecture"></a>
## ✨ Three-Layer Architecture, Cascade Trigger & Math Model

```mermaid
flowchart LR
    Start["New Conversation<br/>SessionStart Hook / read_core_memory<br/>(&lt;60ms + Zero-Token Auto-Archive)"] --> Core["Layer 1: Core Cortex<br/>data/core_memory.md<br/>(2500-char Soft Limit)"]
    Start --> Working["Layer 2: Working Hippocampus<br/>data/memory.db (working)<br/>Unlimited · Top-6 by Retention"]
    Chat["Multi-AI Concurrent Recall &amp; Write<br/>Standard MCP (SQLite WAL)"] --> Working
    Chat <-->|"Offline ONNX Semantic + BM25<br/>Hybrid Recall &amp; Hebbian Boost"| Archive["Layer 3: Cold Archive<br/>data/memory.db (archive)<br/>(0 Idle Context Cost)"]
    Pressure["Stage 1: Sleep Watermark<br/>writes≥6 / promote≥3 / working≥12<br/>(Zero Cron · No Calendar Lock)"] --> Sleep["Sleep Consolidation<br/>sleep-consolidate"]
    Sleep -->|"Retention &lt; 0.25 -&gt; Archive"| Archive
    Sleep -->|"Distill Overwrite + Reset Watermark"| Core
    Core -->|"Stage 2: Portrait Cascade<br/>(Single-Rewrite-Proof)<br/>≥3 substantive updates (≥8%)<br/>or ≥4 anchors + 1 update"| Portrait["Multi-AI Growth Mirror Album<br/>data/portrait.md<br/>+ Immutable data/portraits/<br/>(0 Startup Body Injection)"]
```

### Mathematical Model

- **Memory Stability** (combining importance $I \in [1, 5]$, recall count $n$, and emotional anchor multiplier $\gamma_{\text{anchor}} = 1.6$):
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
- **Retention Score** (after $t$ days since last access, with gentle $+0.08 \cdot e^{-t/S}$ boost for `anchor` memories):
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **Hybrid Recall Score** (cosine noise-floor normalization `[0.45, 0.78] -> [0, 1]` + Okapi BM25):
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$
- **Single-Rewrite-Proof Portrait Cascade**:
  Each `update_core_memory` computes $\Delta = 1 - \text{SequenceMatcher}(\text{old}, \text{new})$. Only edits with $\Delta \ge 0.08$ increment `effective_core_updates` by **at most `+1`** per call, ensuring a single big rewrite never spam-triggers a portrait update.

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
## 🧰 Built-In 12 MCP Tools & 2 Companion Skills

| Tool | Layer | Description |
| :--- | :---: | :--- |
| `remember` | Hippocampus | Store a working memory (supports `category="anchor"` `1.6×` boost), auto-deduplicate (cos ≥ 0.90), and return `sleep_status` |
| `recall_memory` | Hybrid Recall | Offline ONNX semantic + BM25 recall across working & archive layers; triggers Hebbian boost (archived items reactivate after 2 recalls) |
| `list_memories` | Inspection | Transparently inspect working/archived memories, live retention scores, and review state |
| `update_memory` | Overwrite | Overwrite an existing memory, refresh its vector, and clear its reviewed flag |
| `forget_memory` | Archival | Archive a memory to cold storage by default, or permanently delete with `hard_delete=True` |
| `read_core_memory` | Core Cortex | Read `data/core_memory.md`, run zero-token pruning, and return both `sleep_status` and `portrait_status` |
| `update_core_memory` | Core Cortex | Overwrite `data/core_memory.md` (2500-char non-truncating soft advisory) and advance portrait cascade round by at most `+1` if diff ≥ 8% |
| `sleep_consolidate` | Sleep Replay | Dry-run or apply decay pruning, list unreviewed promotion candidates, and reset high-watermark counters on `apply=True` |
| `read_portrait` | Mirror Album | Read latest `data/portrait.md` and `portrait_status`; set `include_history=True` to list all signed snapshots in `data/portraits/` |
| `update_portrait` | Mirror Album | Write a new page with **mandatory real AI `author` attribution**, permanently archive an immutable snapshot, and reset cascade counters |
| `read_portrait_snapshot` | Mirror Album | Safely read any historical snapshot authored by earlier sessions or other AI models (path-traversal protected) |
| `memory_stats` | Diagnostics | Inspect memory counts, soft-limit status, categories, sleep pressure, and portrait cascade status |

### 2 Companion Skills
1. **`sleep-consolidate`**: Run manually or when `sleep_status.sleep_due` is `true` at a natural pause.
2. **`user-portrait`**: Ask *"Who am I in your eyes?"* or let your current AI co-author a signed new page when `portrait_status.portrait_due` is `true` during casual chat.

---

<a id="customization"></a>
## 🎨 Customization & Parameter Tuning

Every algorithm hyperparameter, dual-stage watermark, interaction rule, and storage path is configurable:

### 1. Zero-Code Environment Variables (set in `mcp_config.json` -> `env`)

| Variable | Default | Purpose & Customization |
| :--- | :---: | :--- |
| `OUR_LIVE_DATA_DIR` | `<plugin>/data` | Custom folder for `core_memory.md`, `memory.db`, and `portrait.md` / `portraits/`. **Point multiple AI clients here to share one brain (SQLite WAL safe)!** |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | Soft character advisory for `core_memory.md` (non-truncating; set `0` to disable) |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | Half-life multiplier for emotional anchor (`category="anchor"`) memories |
| `OUR_LIVE_SLEEP_WRITES` | `6` | New writes since last sleep that trigger `sleep_due = true` |
| `OUR_LIVE_SLEEP_PROMOTE` | `3` | Unreviewed high-importance / anchor candidates that trigger `sleep_due = true` |
| `OUR_LIVE_SLEEP_HIGH_WATERMARK` | `12` | Working-memory count (with recent writes) that triggers `sleep_due = true` |
| `OUR_LIVE_PORTRAIT_CORE_UPDATES` | `3` | Substantive core-memory update rounds required to trigger `portrait_due = true` |
| `OUR_LIVE_PORTRAIT_ANCHORS` | `4` | New emotional anchors (paired with ≥ 1 substantive core update) that trigger `portrait_due = true` |
| `OUR_LIVE_PORTRAIT_MIN_CHANGE_RATIO` | `0.08` | Minimum text diff ratio for an `update_core_memory` call to count as a substantive round |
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

### 3. Personalizing Interaction Style, Core Profile & Mirror Album

- **Customize AI Personality & Boundaries**: Edit `rules/AGENTS.md` directly — tune tone, scene-isolation strictness, emotional anchor rules, or portrait writing guidelines.
- **Full Transparency**: `data/core_memory.md`, `data/portrait.md`, and `data/portraits/` are plain Markdown files you can read, edit, or delete anytime; core memory edits take effect in `< 60 ms` on your next session.

---

<a id="structure-privacy"></a>
## 📁 Repository Structure & Privacy

```text
our-live/
├── plugin.json                    # Antigravity plugin manifest (v1.2.0)
├── hooks.json                     # SessionStart lifecycle hook config
├── mcp_config.example.json        # MCP config template (install.py generates local mcp_config.json)
├── install.py                     # Cross-platform one-command installer & model fetcher
├── requirements.txt               # Minimal 5-package Python dependencies
├── CHANGELOG.md                   # Complete version changelog
├── data/
│   ├── core_memory.example.md     # Starter core memory template (real data is gitignored)
│   └── portrait.example.md        # Starter Growth Mirror Album template (real portraits are gitignored)
├── rules/
│   └── AGENTS.md                  # Anti-stereotyping, scene-isolation, anchor & portrait rules
├── skills/
│   ├── sleep-consolidate/
│   │   └── SKILL.md               # Sleep replay consolidation workflow
│   └── user-portrait/
│       └── SKILL.md               # Multi-AI co-authored Growth Mirror Album workflow
├── server/
│   ├── config.py                  # Paths, hyperparameters & dual-stage watermark env vars
│   ├── decay.py                   # Pure-stdlib Ebbinghaus decay + Hebbian + emotional anchor boost
│   ├── embedder.py                # Offline INT8 ONNX embedding engine
│   ├── scoring.py                 # Hybrid ONNX semantic + BM25 ranking
│   ├── store.py                   # SQLite (WAL) store, dual watermarks & portrait snapshot archive
│   ├── session_hook.py            # Pure-stdlib sub-60ms SessionStart injector (zero portrait body leak)
│   └── memory_mcp.py              # Standard stdio MCP server (12 tools, cross-platform)
└── tests/
    └── verify_our_live.py         # End-to-end latency, recall, anchor & multi-AI portrait tests
```

### Privacy & Security
- `.gitignore` excludes `data/core_memory.md`, `data/portrait.md`, `data/portraits/`, `data/memory.db*`, `data/bge-small-zh-v1.5/`, `mcp_config.json`, and `.venv/` by default.
- If you fork this repository, **never commit your personal `data/core_memory.md`, `data/portrait.md`, `data/portraits/`, or `data/memory.db`** to a public repository.

### License
Released under the [MIT License](LICENSE). Contributions and PRs are welcome!
