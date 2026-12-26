# Our Live · Local Brain-Inspired Long-Term Memory for AI Agents

[简体中文](README.md) | **English**

> **Local, 100% offline, brain-inspired persistent memory** — combining an Ebbinghaus forgetting curve, Hebbian recall reinforcement, offline INT8 ONNX semantic + BM25 hybrid retrieval, and sleep consolidation.
>
> Built natively for **[Antigravity](https://antigravity.google/)**, and powered by a standard **MCP (stdio)** backend (`server/memory_mcp.py`) so it works seamlessly with **Claude Code / Claude Desktop**, **OpenAI Codex / ChatGPT local MCP clients**, **DeepSeek local agents & harnesses (DeepSeek Harness, Cline, Roo Code, Cherry Studio, OpenClaw)**, **Cursor**, **Windsurf**, and more.

---

## 🪄 Zero-Code Setup: Let Your AI Agent Install It for You!

You **don't need to know Git, Python, or terminal commands** — if you already use an AI coding/desktop agent, simply copy one of the prompts below and send it to your agent. It will clone, install, download the ~23 MB offline model, configure MCP + rules, and verify everything for you.

### Option 1: Antigravity (Native Full Experience)

Copy and paste this prompt to Antigravity:

> Please install the open-source local memory plugin `https://github.com/linzhong-ai/our-live` on my computer:
> 1. Clone the repository and run `python install.py` (use `--mirror modelscope` if HuggingFace is slow) to deploy it to Antigravity's global plugins directory;
> 2. Run the end-to-end self-test to verify everything passes, without overwriting any existing personal memory;
> 3. Let me know if any confirmation dialog appears, and tell me how to verify it once installed.

### Option 2: Other AI Agents (Claude Code / Codex / Cursor / Windsurf / DeepSeek Harness / Cline / Cherry Studio)

Copy and paste this prompt to your AI agent:

> Please set up `https://github.com/linzhong-ai/our-live` as your local long-term memory system:
> 1. Clone the repository to a permanent local folder (e.g., `~/our-live`) and run `python install.py --in-place` (or add `--mirror modelscope` if HuggingFace is slow) to set up the virtualenv, download the ~23 MB offline ONNX model, and pass the verification script;
> 2. Register the printed `our-live-memory` MCP server configuration in your current platform/client;
> 3. Load `rules/AGENTS.md` into your system rules/instructions. If this platform does not support automatic `SessionStart` hooks, add this rule: *"At the start of every new conversation, silently call `read_core_memory()` and `list_memories(layer='working', limit=6)` to load long-term and recent context."*
> 4. Call `memory_stats` once setup finishes and confirm everything is working.

### 💡 3 Quick Tips When Collaborating with Your Agent
1. **Slow model download?** Tell your agent: *"Switch to `--mirror modelscope` (or HuggingFace) and retry."*
2. **Hit an error?** Don't panic — copy the exact error message back to your agent and say: *"Fix this error and retry."*
3. **Verify it actually works:** Restart your AI app, open a **brand-new chat**, and say:
   - *"Check `our-live` `memory_stats` and remember that I prefer black coffee."*
   - Then open **another new chat** and ask: *"What kind of coffee do I like?"* If it answers naturally, you're all set!

---

## 🌐 Multi-Platform Compatibility

`our-live` is cleanly decoupled into three parts: **① Standard MCP Memory Server (`server/memory_mcp.py`)**, **② Memory Ethics & Interaction Rules (`rules/AGENTS.md`)**, and **③ Ultra-fast Startup Hook (`server/session_hook.py`)**.

| Platform / Client | Integration Method | Support | Notes |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python install.py` (global plugin) | ⭐⭐⭐⭐⭐ Native | Out-of-the-box MCP + `<60ms` `SessionStart` hook + `AGENTS.md` + `sleep-consolidate` skill |
| **Claude Code / Claude Desktop** | Register `server/memory_mcp.py` via MCP + load `rules/AGENTS.md` into `CLAUDE.md` / project instructions | ⭐⭐⭐⭐⭐ Full | Claude Code can also attach `session_hook.py` as a hook or use the first-turn recall rule |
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

> **One-Line Auto-Recall for Platforms Without `SessionStart` Hooks:**
> Append this single instruction alongside `rules/AGENTS.md` in your platform's System Prompt / Rules:
>
> `At the start of every new conversation, silently call read_core_memory() and list_memories(layer="working", limit=6) to load long-term identity context and fresh working memories.`

> **Pro Tip · Shared Memory Across Multiple AI Platforms:**
> Point `OUR_LIVE_DATA_DIR` to the **same local `data/` directory** across Antigravity, Codex, Claude Code, and DeepSeek Harness — SQLite runs in WAL mode so multiple agents can safely share one evolving personal memory!

---

## Key Features

- **Three-Layer Brain-Inspired Architecture**: Core Cortex (`core_memory.md` plain Markdown) + Working Hippocampus (`memory.db`, `layer='working'`) + Cold Archive (`layer='archive'`, zero idle context token cost).
- **Sub-60ms Startup Hook**: `server/session_hook.py` uses **Python stdlib only** (no `numpy` / `onnxruntime` imports at startup), injecting core & fresh working memories without slowing down new sessions.
- **Offline INT8 ONNX Semantic + BM25 Hybrid Search**: Runs quantized `bge-small-zh-v1.5` (~23 MB, ~1.5–2 ms warm CPU inference) paired with `jieba` Okapi BM25 and cosine noise-floor truncation to enable cross-word semantic recall while blocking unrelated false positives.
- **Modified Ebbinghaus Forgetting + Hebbian Reinforcement**: Higher emotional importance and repeated recall lengthen a memory's half-life; forgotten trivia naturally sinks to the cold archive during sleep consolidation, yet stays retrievable on strong semantic cues.
- **Two Core Memory Ethics Rules** (`rules/AGENTS.md`):
  1. **Anti-Stereotyping Principle**: *Memory is meant to catch you, never to box you in.* The user's present-moment expression is always the highest truth; outdated views are overwritten rather than enforced as labels.
  2. **Scene Isolation**: Stay crisp, direct, and technical during coding, debugging, and study tasks — never force casual-chat jokes or irrelevant memories into focused work.
- **100% Local & Transparent**: Plain Markdown + local SQLite under `data/`. Inspect, edit, archive, or delete any record anytime. Zero telemetry, zero cloud upload.

---

## Three-Layer Architecture

```mermaid
flowchart LR
    Start["New Conversation<br/>SessionStart Hook / First-Turn Recall"] --> Core["Layer 1: Core Cortex<br/>data/core_memory.md<br/>(Concise Plain Markdown)"]
    Start --> Working["Layer 2: Working Hippocampus<br/>data/memory.db (working)<br/>Top-K by Ebbinghaus Retention"]
    Chat["On-Demand Recall & Write<br/>Standard MCP: our-live-memory"] --> Working
    Chat <-->|"Offline ONNX Semantic + BM25<br/>Hybrid Recall & Hebbian Boost"| Archive["Layer 3: Cold Archive<br/>data/memory.db (archive)<br/>(0 Idle Context Cost)"]
    Sleep["Sleep Consolidation<br/>sleep-consolidate"] -->|"Retention < 0.25 -> Archive"| Archive
    Sleep -->|"Distill & Overwrite High-Value Updates"| Core
```

### Mathematical Model

- **Memory Stability** (combining importance $I \in [1, 5]$ and recall count $n$):
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n))$$
- **Retention Score** (after $t$ days since last access):
  $$R(t) = e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5}\right)$$
- **Hybrid Recall Score** (cosine noise-floor normalization `[0.45, 0.78] -> [0, 1]` + Okapi BM25):
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$

---

## Manual CLI Installation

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

## Built-In MCP Tools (`our-live-memory`)

| Tool | Description |
| :--- | :--- |
| `remember` | Store a new working memory with offline ONNX embedding & automatic deduplication/merging (cosine ≥ 0.90) |
| `recall_memory` | Hybrid ONNX semantic + BM25 recall across working & archive layers; triggers Hebbian reinforcement on hit |
| `list_memories` | Transparently inspect working/archived memories with live retention scores |
| `update_memory` | Overwrite an existing memory and refresh its vector when user state changes |
| `forget_memory` | Archive a memory to cold storage by default, or permanently delete with `hard_delete=True` |
| `read_core_memory` | Read `data/core_memory.md` |
| `update_core_memory` | Overwrite `data/core_memory.md` (with soft length-limit guidance) |
| `sleep_consolidate` | Dry-run or apply Ebbinghaus decay pruning & list high-value promotion candidates |
| `memory_stats` | Inspect memory counts, categories, and core file length |

Companion Skill: **`sleep-consolidate`** — Ask your agent to run a sleep consolidation pass to archive decayed trivia and distill lasting changes into `core_memory.md`.

---

## Repository Structure

```text
our-live/
├── plugin.json                    # Antigravity plugin manifest
├── hooks.json                     # SessionStart lifecycle hook config
├── mcp_config.example.json        # MCP config template (install.py generates local mcp_config.json)
├── install.py                     # Cross-platform one-command installer & model fetcher
├── requirements.txt               # Minimal 5-package Python dependencies
├── data/
│   └── core_memory.example.md     # Starter core memory template (real data is gitignored)
├── rules/
│   └── AGENTS.md                  # Anti-stereotyping & scene-isolation guidelines
├── skills/
│   └── sleep-consolidate/
│       └── SKILL.md               # Sleep replay consolidation workflow
├── server/
│   ├── config.py                  # Paths & algorithm hyperparameters
│   ├── decay.py                   # Pure-stdlib Ebbinghaus decay + Hebbian boost
│   ├── embedder.py                # Offline INT8 ONNX embedding engine
│   ├── scoring.py                 # Hybrid ONNX semantic + BM25 ranking
│   ├── store.py                   # SQLite (WAL) store & core_memory.md I/O
│   ├── session_hook.py            # Pure-stdlib sub-60ms SessionStart injector
│   └── memory_mcp.py              # Standard stdio MCP server (cross-platform)
└── tests/
    └── verify_our_live.py         # End-to-end latency, recall, decay & contract tests
```

---

## Privacy & Security

- `.gitignore` excludes `data/core_memory.md`, `data/memory.db*`, `data/bge-small-zh-v1.5/`, `mcp_config.json`, and `.venv/` by default.
- If you fork this repository, **never commit your personal `data/core_memory.md` or `data/memory.db`** to a public repository.

## License

Released under the [MIT License](LICENSE). Contributions and PRs are welcome!
