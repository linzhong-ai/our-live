# Our Live · 本地类人脑长期记忆系统（v2.0.1 · 三轴心智 & 多 AI 共享园区）

**简体中文** | [English](README_EN.md) | [完整更新日志 (Changelog)](CHANGELOG.md)

> **Local, brain-inspired persistent memory for AI agents** — featuring a unified `~/.our-live/` home with a **Three-Axis Mind** (**① per-AI private experiences + read-only cross-AI peer awareness**, **② multi-AI co-authored Growth Mirror Portrait**, and **③ autonomous Self & Relationship Reflection Note**), powered by Ebbinghaus decay (`1.6×` emotional anchor boost), local CPU INT8 ONNX semantic + BM25 recall, and zero-cron high-watermark auto-sleep.
>
> 原生为 **[Antigravity](https://antigravity.google/)** 打造，底层基于标准 **MCP (stdio)** 协议，无缝适配 **DeepSeek Harness（DSH）**、**ChatGPT / OpenAI Codex**、**Claude Desktop / Claude Code**、**Cursor**、**Windsurf**、**Cherry Studio** 等平台——**主 AI 照常对话，所有记忆存储与检索计算全在你的本机完成。**

---

## 📑 目录（点击直达）

- [🆕 本版更新亮点（`v2.0.0` 相比 `v1.3.0` 强在哪？）](#whats-new)
- [🏆 为什么选择 Our Live？（核心优势一览）](#advantages)
- [🪄 傻瓜版教程：让你的 AI 帮你一键装 / 升级 / 多 AI 串门](#beginner-guide)
- [🌐 三轴存储拓扑 & 多平台单代码库接入指南](#multi-platform)
- [✨ 架构图、优先级闸门与数学模型](#architecture)
- [💻 开发者手动安装（命令行版）](#manual-install)
- [🧰 内置 15 大 MCP 工具与 3 个按需技能](#mcp-tools)
- [🎨 个性化定制与参数调优（进阶扩展）](#customization)
- [📁 仓库目录结构与隐私安全说明](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 本版更新亮点（`v2.0.0` 相比 `v1.3.0` 强在哪？）

> 面向老用户快速了解二代架构升级收益；历代完整演进（`v1.0` → `v1.3` → `v2.0` → `v2.0.1`）请查看 👉 **[CHANGELOG.md](CHANGELOG.md)**。
>
> **🔧 `v2.0.1` 工程加固补丁**：新增共享画像跨平台文件锁与 `os.replace` 原子落盘（防多 AI 并发覆盖）、离线模型下载 SHA256 完整性校验、依赖主版本上限，以及 `install.py` 升级前自动备份用户修改的 `AGENTS.md` / `config.py`。

| 维度 | `v1.3.0`（上一版） | `v2.0.0`（二代完整架构） | 带来的实际好处 |
| :--- | :--- | :--- | :--- |
| **三轴心智模型** | 只有“事实经历”与“我眼中的你（成长镜像册）”两轴 | **新增 AI 自主维护的「自我认知与关系手记」**（`agents/<id>/self_note.md` + `self_notes/` 永久快照） | 让关系不止于“越来越熟的资料库”，而是随真实经历自然长出自我定位与分寸；仅情感锚点慢触发、绝不演戏、无质变可直接 `keep_unchanged=True` |
| **服务端模块化** | `store.py` 单文件突破千行，5 个职责耦合 | **拆解为 `store.py` + `peers.py` + `journals.py`** 三大单一职责模块 | 结构清澈、易扩展、零重复快照代码，总代码量更精简 |
| **跨 AI 画像同步** | 各 AI 各自本地记录最新画像执笔人，容易失步 | **新增全局 `~/.our-live/portrait_meta.json`** 同步最新执笔人与快照（缺失时自动解析快照头） | 无论哪个 AI 续写了成长镜像册，其他 AI 立刻感知真实最新状态 |
| **开场防刷屏闸门** | 多个水位可能同时弹出多条提醒 | **`SessionStart` 加入单通知优先级闸门**（`sleep` > `portrait` > `self_reflection`） | 一次开场最多 1 条轻提醒，绝不刷屏打扰 |
| **工具与规则减脂** | 16 个工具；`AGENTS.md` 约 2,559 字每轮常驻 | **收敛为 15 个对称工具**（`read_portrait_snapshot` 并入 `read_portrait`）；**`AGENTS.md` 瘦身 55% 至 ~1,164 字** | 详尽流程下沉至 3 个平时 0 开销的按需 `SKILL.md`，省 Token 且降低中小模型选工具负担 |

---

<a id="advantages"></a>
## 🏆 为什么选择 Our Live？（核心优势一览）

1. **🧭 完整的「三轴类人脑心智」**：**事实经历**（三层记忆 + 艾宾浩斯遗忘 + `1.6×` 情感锚点）+ **成长镜像册**（多 AI 署名记录眼中真实的你）+ **自主自我手记**（AI 自己决定自我定位与关系边界，而非外部扮演脚本）。
2. **🤝 多 AI 独立日记本 + 物理级只读串门**：全电脑统一 `~/.our-live/` 根目录，每个 AI 读写自己的 `agents/<id>/`，对其他 AI 强制 SQLite `mode=ro` + `query_only=ON` 只读串门——既能跨端无缝接住你的生活近况，又零覆盖、零人设串台。
3. **⚡ 记忆存本地，检索算本地**：你的主 AI 照常对话，但所有记忆存储（明文 Markdown + SQLite）与检索计算均在本机 CPU 完成——不上传任何第三方记忆云、无需额外买 Embedding API；共享 23 MB 量化中文 ONNX 模型，`~1.5 ms` 本机热推理、`< 75 ms` 开场唤醒，带余弦底噪截断防误触发。
4. **🌙 零定时任务 · 纯压力驱动 + 单通知闸门**：彻底抛弃死板 Cron——过期琐事纯本地 0 额度静默归档；活跃水位触发睡眠重放、深层演进级联触发成长镜像册（防单次重写打爆）、情感锚点慢触发自我自省；且单次开场最多浮出 1 条提示，零刷屏。
5. **🛡️ 有温度更有边界**：防刻板印象最高铁律（*记忆是用来接住对方的，不是用来框住对方的*）+ 场景隔离（写代码干脆高效，闲聊自然有温度）+ 反巴纳姆铁律 + 反演戏底线。
6. **🔒 彻底透明 & 零代码傻瓜上手**：纯明文文件全在 `~/.our-live/` 随时可看可改；复制一句话发给你的 AI 就能自动装好并无损迁移旧库！

---

<a id="beginner-guide"></a>
## 🪄 傻瓜版教程：不会写代码？直接让你的 AI 帮你装！

### 场景 1：新用户 · Antigravity 一键安装（原生长出全部功能）

> 请帮我把 GitHub 上的本地记忆插件 `https://github.com/linzhong-ai/our-live`（`v2.0.0`）安装到我的电脑上：
> 1. 克隆到本地后运行 `python install.py --mirror modelscope`（如国内镜像慢可自动切默认源），将插件部署到 Antigravity 全局插件目录并初始化 `~/.our-live/` 统一根目录；
> 2. 跑通 `tests/verify_our_live.py` 确认 9 项架构校验全部通过，不要覆盖已有记忆；
> 3. 装完告诉我如何重启验收。

### 场景 2：电脑里已有第 1 个 AI 装好了，接入第 2 个 AI（单代码库复用，免重复装环境与模型！）

> **最佳实践（单代码库多身份）**：电脑里只需要一份 `our-live` 代码和 `.venv`，把下面这段发给第 2 个 AI（DeepSeek Harness / Claude Code / Codex / Cursor），让它直接复用同一份 `memory_mcp.py`，仅配自己的 `OUR_LIVE_AGENT_ID` 和 `OUR_LIVE_AGENT_NAME`：

> 我电脑上已经在 `~/.gemini/config/plugins/our-live`（或你的安装路径）装好了 `our-live v2.0.0`，统一根目录在 `~/.our-live`。请直接复用这份本地运行时接入为你自己的记忆系统（不要重新建虚拟环境或覆盖 `agents/` 下其他 AI 的数据）：
> 1. 使用该目录下的 `.venv` Python 和 `server/memory_mcp.py` 注册标准 stdio MCP 服务 `our-live-memory`，在 `env` 中设置 `OUR_LIVE_HOME` 指向 `~/.our-live`，并将 `OUR_LIVE_AGENT_ID` 设为你的专属 ID（如 `deepseek-harness` / `claude-code` / `codex`）、`OUR_LIVE_AGENT_NAME` 设为你的真实平台名；
> 2. 将 `rules/AGENTS.md` 加入你的全局规则（并记下 `skills/` 下的 3 个按需技能）；若当前平台无 `SessionStart` 钩子，规则中补充“新对话首轮静默调用 `read_core_memory()` 加载核心记忆、自身自我手记与伙伴近期只读动态”；
> 3. 重载后调用 `list_agents()` 和 `memory_stats()` 帮我验收。

### 场景 3：独立全新安装到其他 AI 平台（未装 Antigravity 时）

> 克隆 `https://github.com/linzhong-ai/our-live` 到固定目录（如 `~/our-live`），运行 `python install.py --in-place --agent-id <平台ID> --agent-name "<平台显示名>" --mirror modelscope`，把输出的标准 MCP 配置接入当前平台，加载 `rules/AGENTS.md` 并调用 `memory_stats()` 验收。

### 场景 4：老用户 · 从 `v1.0`～`v1.3` 无损升级到 `v2.0.0`

> 请帮我先备份现有的记忆目录，然后拉取 `https://github.com/linzhong-ai/our-live` 最新 `v2.0.0` 代码并运行 `python install.py`（或 `--in-place`），自动无损升级至模块化 `v2.0.0` 架构并跑通 `tests/verify_our_live.py` 9 项校验，确认既有记忆与成长镜像册完整无损。

---

<a id="multi-platform"></a>
## 🌐 三轴存储拓扑 & 多平台单代码库接入指南

### 统一根目录布局（`~/.our-live/`）

```text
~/.our-live/
├── models/
│   └── bge-small-zh-v1.5/            # 全电脑共享 23 MB 离线量化中文 ONNX 模型（仅下一次）
├── portrait.md                        # [轴2] 共享成长镜像册最新页（主角：用户本人）
├── portrait_meta.json                 # 全局同步元数据（最新执笔人、时间与快照名）
├── portraits/                         # 多 AI 署名永久不可变快照相册
└── agents/                            # [轴1 & 轴3] 各 AI 专属目录：自写、伙伴只读
    ├── gemini-antigravity/
    │   ├── agent.json                 # 伙伴显示名元数据
    │   ├── core_memory.md             # 自身核心皮层（软上限 2500 字不截断）
    │   ├── memory.db                  # 自身海马体 + 冷档案库（SQLite WAL）
    │   ├── self_note.md               # [轴3] 自身自主自我与关系手记（仅注入给自己，绝不透传他处）
    │   └── self_notes/                # 自我手记不可变历史快照
    └── deepseek-harness/              # 同构独立目录，绝不互相覆盖与串人设
```

### 通用 MCP 配置示例（多 AI 复用同一份运行时，仅改最后两行身份）

**标准 JSON**（Antigravity / Claude / Cursor / Windsurf / Cline / Cherry Studio）：

```json
{
  "mcpServers": {
    "our-live-memory": {
      "command": "/你的安装路径/our-live/.venv/bin/python",
      "args": ["-X", "utf8", "/你的安装路径/our-live/server/memory_mcp.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "OUR_LIVE_HOME": "/你的用户目录/.our-live",
        "OUR_LIVE_AGENT_ID": "claude-code",
        "OUR_LIVE_AGENT_NAME": "Claude Code"
      }
    }
  }
}
```
*(Windows 下 `command` 为 `C:\\你的安装路径\\our-live\\.venv\\Scripts\\python.exe`，`OUR_LIVE_HOME` 为 `C:\\Users\\<用户名>\\.our-live`。)*

**TOML**（OpenAI Codex CLI `~/.codex/config.toml`；*注：该路径针对 Codex CLI，Codex 桌面端请按客户端实际 MCP 配置入口确认*）：

```toml
[mcp_servers.our-live-memory]
command = "C:/你的安装路径/our-live/.venv/Scripts/python.exe"
args = ["-X", "utf8", "C:/你的安装路径/our-live/server/memory_mcp.py"]

[mcp_servers.our-live-memory.env]
PYTHONIOENCODING = "utf-8"
OUR_LIVE_HOME = "C:/Users/<用户名>/.our-live"
OUR_LIVE_AGENT_ID = "codex"
OUR_LIVE_AGENT_NAME = "Codex"
```

---

<a id="architecture"></a>
## ✨ 架构图、优先级闸门与数学模型

```mermaid
flowchart LR
    subgraph Root["统一根目录 ~/.our-live/"]
        Model["共享离线模型<br/>models/bge-small-zh-v1.5"]
        A["AI A 专属目录<br/>core_memory + memory.db<br/>+ 私密 self_note.md"]
        B["AI B 专属目录<br/>core_memory + memory.db<br/>+ 私密 self_note.md"]
        Portrait["共享成长镜像册<br/>portrait.md + portrait_meta.json<br/>+ portraits/ 永久快照"]
    end

    AG["Antigravity (Gemini)"] -->|"R/W 自写"| A
    AG -.->|"SQLite mode=ro 只读串门<br/>(绝不读对方 self_note)"| B
    AG -->|"署名续写用户侧写"| Portrait

    DSH["DeepSeek Harness / Claude / Codex"] -->|"R/W 自写"| B
    DSH -.->|"SQLite mode=ro 只读串门<br/>(绝不读对方 self_note)"| A
    DSH -->|"署名续写用户侧写"| Portrait
```

### 核心算法与双闸门机制

- **抗遗忘稳定度**（重要度 $I \in [1, 5]$、赫布回忆次数 $n$、情感锚点倍率 $\gamma_{\text{anchor}} = 1.6$）：
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
- **实时保留分**（距上次访问 $t$ 天，情感锚点附加柔和鲜活加权 $+0.08 \cdot e^{-t/S}$）：
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **跨 AI 联合混合检索分**（中文余弦底噪截断 `[0.45, 0.78] -> [0, 1]` + jieba Okapi BM25）：
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$
- **成长镜像册防单次打爆**：覆写 `core_memory.md` 计算文本变化率 $\Delta = 1 - \text{SequenceMatcher}(\text{old}, \text{new})$，仅当 $\Delta \ge 0.08$ 时有效更新轮次 $+1$（单次上限严格为 $+1$）。
- **开场单通知优先级闸门**：`SessionStart` 每次最多浮出 **1 条**维护提醒，严格按 `sleep_due` > `portrait_due` > `self_reflection_due` 顺延，杜绝多条提醒同时刷屏。

---

<a id="manual-install"></a>
## 💻 开发者手动安装（命令行版）

环境要求：**Python 3.10+**。

```bash
git clone https://github.com/linzhong-ai/our-live.git
cd our-live

# Antigravity 原生部署
python install.py --mirror modelscope

# 其他平台独立部署（自动接入全局 ~/.our-live 与共享模型）
python install.py --in-place --agent-id deepseek-harness --agent-name "DeepSeek Harness" --mirror modelscope
```
*(海外网络可省略 `--mirror modelscope`，自动优先尝试 HuggingFace。)*

---

<a id="mcp-tools"></a>
## 🧰 内置 15 大 MCP 工具与 3 个按需技能

| 工具名 | 权限范围 | 说明 |
| :--- | :---: | :--- |
| `remember` | 自身 R/W | 写入自身海马体（支持 `category="anchor"` `1.6×` 加成），自动向量去重合并并返回 `sleep_status` |
| `recall_memory` | **跨 AI 联合** | 本机 CPU ONNX 语义 + BM25 混合回忆，`scope="all"` 默认联合检索自身与伙伴（伙伴严格只读） |
| `list_memories` | 自身 / 跨 AI | 按实时保留分优先列出自身、指定伙伴（只读）或 `all` 记忆列表 |
| `list_agents` | **全局只读** | 列出 `~/.our-live/agents/` 下全部 AI 伙伴、读写权限、记忆数与最近活跃时间 |
| `read_peer_memories` | **伙伴只读** | 串门查看其他 AI 伙伴记录的用户近期动态（支持按 `agent_id` 查看及可选对方 `core_memory.md`，绝不读对方 `self_note`） |
| `update_memory` | 自身 R/W | 覆写更新自身已有记忆并刷新向量 |
| `forget_memory` | 自身 R/W | 默认归档至冷库，`hard_delete=True` 时彻底删除 |
| `read_core_memory` | 自身 + 伙伴摘要 | 读取自身 `core_memory.md` 与 `self_note.md`，零消耗归档自身过期琐事，返回三套水位与伙伴近期只读摘要 |
| `update_core_memory` | 自身 R/W | 覆写自身核心记忆（2500 字软上限不截断），实质变化 ≥ 8% 单次最多 +1 计入画像水位 |
| `sleep_consolidate` | 自身 R/W | 预览或执行自身海马体衰减归档，列出待晋升条目并在 `apply=True` 时重置睡眠水位 |
| `read_portrait` | 共享只读 | 读取 `~/.our-live/portrait.md` 与全局同步状态；支持 `include_history=True` 列清单及 `snapshot_filename` 安全读历史快照 |
| `update_portrait` | 共享署名写 | 执笔更新面向**用户本人**的成长镜像册，自动归档快照并同步 `portrait_meta.json` |
| `read_self_note` | **自身私密** | 读取自身 `self_note.md` 及自省水位；支持 `include_history=True` 列清单及 `snapshot_filename` 安全读历史快照 |
| `update_self_note` | **自身自主写** | 由当前 AI 自主更新流动自我与关系手记（归档 `self_notes/` 并重置水位）；无质变可传 `keep_unchanged=True` |
| `memory_stats` | 全局体检 | 查看自身身份、统计、伙伴清单与三套水位（睡眠 / 成长镜像册 / 自我自省） |

### 3 个按需加载技能（平时 0 上下文开销）
1. **`sleep-consolidate`**：海马体衰减归档、核心皮层蒸馏覆写与睡眠水位重置。
2. **`user-portrait`**：多 AI 署名共写面向用户本人的成长镜像册（反巴纳姆铁律）。
3. **`self-reflection`**：当前 AI 基于真实情感锚点自主评估并维护自己的自我与关系手记（反表演、拒绝硬凑）。

---

<a id="customization"></a>
## 🎨 个性化定制与参数调优（进阶扩展）

### 1. 免改代码的环境变量（配置在 MCP `env` 中）

| 环境变量 | 默认值 | 作用 |
| :--- | :---: | :--- |
| `OUR_LIVE_HOME` | `~/.our-live` | 全电脑统一共享根目录 |
| `OUR_LIVE_AGENT_ID` | `default` | 当前 AI 专属目录名（如 `gemini-antigravity`、`deepseek-harness`） |
| `OUR_LIVE_AGENT_NAME` | 同 `AGENT_ID` | 伙伴可读名与成长镜像册默认署名 |
| `OUR_LIVE_PEER_SESSION_TOP_K` | `3` | 开场透传其他 AI 伙伴只读近况条数（`0` 关闭自动透传） |
| `OUR_LIVE_INJECT_SELF_NOTE` | `1` | 是否在开场轻度注入自身 `self_note.md`（设为 `0` 关闭） |
| `OUR_LIVE_SELF_NOTE_SOFT_LIMIT` | `600` | 自我与关系手记正文软上限字数 |
| `OUR_LIVE_SELF_REFLECTION_ANCHORS` | `3` | 新沉淀多少条真实情感锚点触发自我手记自省提醒 |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | 核心皮层 `core_memory.md` 软上限（不截断，`0` 关闭提示） |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | 情感锚点抗遗忘半衰期倍率 |
| `OUR_LIVE_SLEEP_WRITES` / `_PROMOTE` / `_HIGH_WATERMARK` | `6` / `3` / `12` | 高水位自动睡眠阈值 |
| `OUR_LIVE_PORTRAIT_CORE_UPDATES` / `_ANCHORS` / `_MIN_CHANGE_RATIO` | `3` / `4` / `0.08` | 成长镜像册防单次打爆级联触发阈值 |
| `OUR_LIVE_MODEL_DIR` / `OUR_LIVE_EMBEDDING_MODEL` | `~/.our-live/models/bge-small-zh-v1.5` | 自定义离线 ONNX 模型目录与名称 |
| `OUR_LIVE_DATA_DIR` | *(留空)* | 仅当需要把某个 AI 彻底隔离在独立单目录时手动指定 |

### 2. 算法曲线超参调优（`server/config.py`）

`BASE_STABILITY_DAYS` (`3.0`)、`IMPORTANCE_STABILITY_FACTOR` (`0.8`)、`ACCESS_STABILITY_FACTOR` (`0.5`)、`FORGET_THRESHOLD` (`0.25`)、`SESSION_TOP_K` (`6`)、`HYBRID_ALPHA` (`0.75`)、`SEMANTIC_NOISE_FLOOR` (`0.45`)、`RECALL_MIN_SCORE` (`0.24`)、`DUPLICATE_SIM_THRESHOLD` (`0.90`)。

---

<a id="structure-privacy"></a>
## 📁 仓库目录结构与隐私安全说明

```text
our-live/
├── plugin.json                    # Antigravity 插件清单（v2.0.0）
├── hooks.json                     # SessionStart 生命周期钩子配置
├── mcp_config.example.json        # v2.0.0 统一根目录 MCP 配置模板
├── install.py                     # 跨平台一键安装、共享模型缓存与旧库无损迁移脚本
├── requirements.txt               # 精简 Python 依赖（仅 5 个包）
├── CHANGELOG.md                   # 完整版本更新日志
├── data/
│   ├── core_memory.example.md     # 长期核心记忆模板
│   ├── portrait.example.md        # 成长镜像册模板
│   └── self_note.example.md       # 自主自我与关系手记模板
├── rules/
│   └── AGENTS.md                  # 精炼版 6 条硬底线（~1,164 字）
├── skills/
│   ├── sleep-consolidate/SKILL.md # 睡眠重放整理技能
│   ├── user-portrait/SKILL.md     # 多 AI 署名共写用户成长镜像册技能
│   └── self-reflection/SKILL.md   # AI 自主自我与关系手记技能
├── server/
│   ├── config.py                  # ~/.our-live 统一根目录、local_agent.json 与全部可调参数
│   ├── decay.py                   # 纯标准库艾宾浩斯遗忘 + 赫布强化 + 情感锚点加成
│   ├── embedder.py                # 离线 INT8 ONNX 中文向量推理引擎
│   ├── scoring.py                 # 跨 AI 联合 ONNX 语义 + jieba BM25 混合打分
│   ├── store.py                   # SQLite (WAL) 核心存储与高水位睡眠状态机
│   ├── peers.py                   # 跨 AI 物理只读串门模块（mode=ro + query_only）
│   ├── journals.py                # 统一不可变快照手记引擎（Portrait + SelfNote + portrait_meta.json）
│   ├── session_hook.py            # 纯标准库毫秒级唤醒（含单通知优先级闸门）
│   └── memory_mcp.py              # 常驻标准 stdio MCP Server（15 大高内聚工具）
└── tests/
    └── verify_our_live.py         # 9 项端到端架构、权限隔离、全局同步与优先级闸门验证
```

### 隐私与安全说明
- 所有个人记忆、侧写与手记默认存于仓库之外的 `~/.our-live/`，`.gitignore` 同时屏蔽一切真实数据文件、`mcp_config.json`、`local_agent.json`、`.upgrade_backups/` 与 `.venv/`。Fork 二次开发时切勿提交个人记忆文件。
- **关于明文存储**：本插件刻意采用未加密的明文 Markdown + SQLite，以换取 100% 透明与随时可手动编辑；本机同权限进程可读，公共电脑请配合操作系统用户隔离或磁盘加密（如 BitLocker / FileVault）使用。

### License
本项目采用 [MIT License](LICENSE) 开源，欢迎使用、交流与提交 PR。
