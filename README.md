# Our Live · 本地类人脑长期记忆系统（v1.3.0 · 多 AI 独立日记本 & 只读串门）

**简体中文** | [English](README_EN.md) | [完整更新日志 (Changelog)](CHANGELOG.md)

> **Local, brain-inspired persistent memory for AI agents** — unified `~/.our-live/` home with **per-AI private notebooks (own-write) + strict read-only cross-AI peer awareness**, Ebbinghaus forgetting curve, `1.6×` emotional anchor boost, offline INT8 ONNX semantic + BM25 recall, zero-cron high-watermark auto-sleep, and a **multi-AI co-authored Growth Mirror Portrait**.
>
> 原生为 **[Antigravity](https://antigravity.google/)** 打造，同时底层基于标准 **MCP (stdio)** 协议，可无缝接入 **DeepSeek Harness（DSH）**、**ChatGPT / OpenAI Codex**、**Claude Desktop / Claude Code**、**Cursor**、**Windsurf**、**Cherry Studio** 等 AI 平台——**电脑里每个 AI 各自写自己的日记本，又能互相只读串门知道你的近况，并共同署名续写成长镜像册！**

---

## 📑 目录（点击直达）

- [🆕 本版更新亮点（`v1.3.0` 相比 `v1.2.0` 强在哪？）](#whats-new)
- [🏆 为什么选择 Our Live？（核心优势一览）](#advantages)
- [🪄 傻瓜版教程：让你的 AI 帮你一键装 / 升级 / 多 AI 串门](#beginner-guide)
- [🌐 多 AI 独立日记本 & 跨平台接入指南](#multi-platform)
- [✨ 共享根目录架构、权限隔离与数学模型](#architecture)
- [💻 开发者手动安装（命令行版）](#manual-install)
- [🧰 内置 14 大 MCP 工具与 2 个核心技能](#mcp-tools)
- [🎨 个性化定制与参数调优（进阶扩展）](#customization)
- [📁 仓库目录结构与隐私安全说明](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 本版更新亮点（`v1.3.0` 相比 `v1.2.0` 强在哪？）

> 面向老用户快速了解升级收益；历代版本（含 `v1.2.0` / `v1.1.0` / `v1.0.0`）完整变更记录请查看独立页面 👉 **[CHANGELOG.md](CHANGELOG.md)**。

| 维度 | `v1.2.0`（上一版） | `v1.3.0`（本版升级） | 带来的实际好处 |
| :--- | :--- | :--- | :--- |
| **多 AI 存储结构** | 默认存在各自插件目录下的 `data/`，不同 AI 各自克隆就容易分家；直接混写同一份文件又容易串人设 | **全电脑统一根目录 `~/.our-live/` + 各 AI 独立日记本 `agents/<agent_id>/`** + 全局共享模型 `~/.our-live/models/` | 无论装多少个 AI、代码放哪盘，**默认自动汇合到同一根目录**；模型全电脑只下一次；各自写各自的，零覆盖、零锁争抢、零人设串台 |
| **跨 AI 串门权限** | 需手动指定同路径混读混写，难以分清哪条记忆是谁记的 | **物理级「自写、他读」权限隔离**（SQLite `mode=ro` + `query_only=ON`）+ 开场与 `read_core_memory()` 轻度透传其他 AI 伙伴最新 3 条只读近况 | 你在 Antigravity 聊完切到 DeepSeek / Claude，新伙伴能自然知道你的近况、不用重讲前情，同时绝不冒充对方身份、绝不篡改对方记忆 |
| **跨 AI 联合检索与工具** | 12 个工具，仅检索单库 | **升级至 14 个 MCP 工具**：新增 `list_agents()`、`read_peer_memories()`，`recall_memory(scope="all")` 默认跨 AI 联合检索并标注 `agent_name` / `read_only` | 一句回忆就能同时翻遍自己和所有其他 AI 伙伴记下的线索，高权重情感锚点优先浮出 |
| **成长镜像册体验** | 偶有 AI 把用户侧写写偏成 AI 自传 | **明确规定侧写主角为「执笔 AI 眼中的用户本人」**，且 `portrait.md` / `portraits/` 统一托管在 `~/.our-live/` 根目录，支持 `OUR_LIVE_AGENT_NAME` 自动署名兜底 | 多个 AI 真正围绕“不同视角下真实的你”接力续写，历史快照永久汇总在同一个相册目录 |
| **老版本升级成本** | — | **`install.py` 自动无损迁移旧库与旧模型**（老目录保留作退路）；仅覆盖代码也自动兜底读旧库 | `v1.0`～`v1.2` 用户平滑升级零丢失 |

---

<a id="advantages"></a>
## 🏆 为什么选择 Our Live？（核心优势一览）

相比市面上常见的“云端记忆插件”或“多 AI 混写同一份文本的简易记忆”，`our-live` 专门解决了 7 个真实痛点：

1. **🤝 独创「各写各的 + 跨 AI 只读串门」多伙伴陪伴架构**：所有 AI 共享统一根目录 `~/.our-live/`，但每个 AI 拥有自己独立的 `agents/<agent_id>/` 日记本（自写）并对其他伙伴保持物理级只读串门（他读）——既有“每个 AI 都记得你在别处聊过的近况”的连续陪伴感，又彻底杜绝人设串台与互相覆盖。
2. **🧠 真正会“遗忘”与“重感情”的类人脑设计**：改良艾宾浩斯遗忘 + 赫布回忆强化 + **情感锚点 `1.6×` 抗遗忘加成**，琐事自然沉底、真诚共鸣越聊越牢。
3. **🪞 多 AI 署名共写「成长镜像册」**：统一存放在 `~/.our-live/portrait.md` 与 `portraits/`，Antigravity、DeepSeek Harness、Claude Code、Codex 围绕“眼中真实的你”各自署名接力续写，反巴纳姆铁律拒绝套话，历代视角永久留存。
4. **⚡ 100% 本地离线 + 毫秒级响应**：`SessionStart` 钩子纯标准库 `< 70 ms` 热启动；23 MB INT8 量化 ONNX 模型全局共享仅下载一次，纯 CPU 推理仅 **~1.5 ms**，搭配 `jieba` BM25 与中文余弦底噪截断，精准跨词联想且不串台。
5. **🌙 零定时任务、零空跑的双级高水位触发**：过期琐事纯本地 0 额度归档；海马体满水位触发**睡眠重放**，深层记忆累计多轮实质演进再级联触发**成长镜像册**更新（防单次大改打爆），离线数月回来也 0 空跑、0 堆积。
6. **🛡️ 有温度更有边界（防刻板印象 + 场景隔离 + 绝不串戏）**：记忆是用来接住对方的，不是用来框住对方的；查报错/写代码时干脆利落，闲聊时自然接住默契；串门看到伙伴记忆时知背景而不冒领。
7. **🔒 彻底透明的本地隐私 + 零代码傻瓜上手**：纯文本 Markdown + SQLite 全存在你本机，零数据上传；复制一段提示词就能让 AI 自己装好并自动接入共享根目录！

---

<a id="beginner-guide"></a>
## 🪄 傻瓜版教程：不会写代码？直接让你的 AI 帮你装！

你**不需要懂 Git、Python 或命令行**——把下面对应的提示词直接发给你的 AI 智能体即可。

### 场景 1：新用户 · Antigravity 一键安装（原生长出全部功能）

> 请帮我把 GitHub 上的本地记忆插件 `https://github.com/linzhong-ai/our-live` 安装到我的电脑上：
> 1. 克隆到我电脑里，运行 `python install.py --mirror modelscope`（如国内源慢可自动切默认源），将代码部署到 Antigravity 全局插件目录、并在 `~/.our-live` 初始化共享根目录和我的 `gemini-antigravity` 专属日记本；
> 2. 装完后运行自检测试确认通过，不要覆盖我已有的个人记忆；
> 3. 全程遇到需要确认弹窗的地方提醒我，装完告诉我怎么验证。

### 场景 2：电脑里已有第 1 个 AI 装好了，接入第 2 个 AI（DeepSeek Harness / Claude Code / Codex / Cursor）开启「独立日记本 + 只读串门」

> **核心原则：无需重复下载 23 MB 模型，只需让第 2 个 AI 指向同一个 `OUR_LIVE_HOME`（`~/.our-live`）并配置它自己的 `OUR_LIVE_AGENT_ID` 与 `OUR_LIVE_AGENT_NAME`！**

> 我电脑上已经安装了 `our-live v1.3.0`，统一共享根目录在 `~/.our-live`（代码在 `~/.gemini/config/plugins/our-live` 或自定义目录）。请你接入这套记忆系统，拥有**你自己专属的日记本**，同时能只读串门查看其他 AI 伙伴记录的我的近况：
> 1. 复用现有 `our-live` 的 `.venv` Python 和 `server/memory_mcp.py` 注册标准 stdio MCP 服务 `our-live-memory`，在 `env` 里设置 `OUR_LIVE_HOME` 指向 `~/.our-live`，并把 `OUR_LIVE_AGENT_ID` 设为你的专属 ID（例如 `deepseek-harness` / `claude-code` / `codex`）、`OUR_LIVE_AGENT_NAME` 设为你的真实平台名；
> 2. 读取仓库里的 `rules/AGENTS.md`（以及 `skills/sleep-consolidate/SKILL.md`、`skills/user-portrait/SKILL.md`）写入你的全局规则；若当前平台无启动钩子，追加一条：“每次新对话首轮静默调用 `read_core_memory()` 唤醒自身核心记忆与其他 AI 伙伴的近期只读动态”；
> 3. 配完重启后调用 `list_agents()` 和 `read_peer_memories()` 验收，确认能看到自己（`read_write`）和其他伙伴（`read_only`）。

### 场景 3：独立全新安装到其他 AI 平台（没装 Antigravity 时）

> 请帮我把 GitHub 上的开源项目 `https://github.com/linzhong-ai/our-live` 接入为你自己的本地长期记忆系统：
> 1. 克隆到本地固定目录（如 `~/our-live`），运行 `python install.py --in-place --agent-id <你的平台ID> --agent-name "<你的平台显示名>" --mirror modelscope` 完成环境、共享模型下载与自检；
> 2. 把脚本输出的 `our-live-memory` 标准 MCP 配置接入你当前平台，并加载 `rules/AGENTS.md`；若无 `SessionStart` 钩子，规则中补充“新对话首轮静默调用 `read_core_memory()`”；
> 3. 全部配完调用 `memory_stats()` 和 `list_agents()` 帮我验收。

### 场景 4：老用户 · 从 `v1.0`～`v1.2` 无损升级到 `v1.3.0`

> 请帮我把本地已安装的 `our-live` 拉取最新 `https://github.com/linzhong-ai/our-live` 升级到 `v1.3.0`：先备份我现有的 `data/` 目录，再运行 `python install.py`（或 `--in-place --agent-id <你的ID> --agent-name "<你的名称>"`），它会自动把原有记忆、成长镜像册和模型无损迁移到全局 `~/.our-live/` 并生成 `local_agent.json` 与最新 MCP 配置；最后跑通 `tests/verify_our_live.py` 确认数据完整无损。

---

<a id="multi-platform"></a>
## 🌐 多 AI 独立日记本 & 跨平台接入指南

### 统一根目录布局（`~/.our-live/`）

```text
~/.our-live/
├── models/
│   └── bge-small-zh-v1.5/            # 全电脑共享一份 23 MB 离线中文模型（仅下载一次）
├── portrait.md                        # 共享成长镜像册最新页（多 AI 接力共写，主角是用户本人）
├── portraits/                         # 永久不可变历史快照（按时间与 AI 署名自动归档）
│   ├── 2026-12-27_1838_Gemini-Antigravity.md
│   └── 2026-12-27_1916_DeepSeek-Harness.md
└── agents/                            # 同一个目录下：各写各的，互相只读串门！
    ├── gemini-antigravity/            # Antigravity 专属读写，其他 AI 严格只读
    │   ├── agent.json
    │   ├── core_memory.md
    │   └── memory.db
    └── deepseek-harness/              # DeepSeek Harness 专属读写，其他 AI 严格只读
        ├── agent.json
        ├── core_memory.md
        └── memory.db
```

### 各平台支持一览

| 平台 / 客户端 | 接入方式 | 建议 `OUR_LIVE_AGENT_ID` | 说明 |
| :--- | :--- | :---: | :--- |
| **Antigravity** | `python install.py` 一键安装 | `gemini-antigravity` | 原生 `<70ms` `SessionStart` 钩子自动加载自身记忆 + 其他伙伴最新 3 条只读近况 |
| **DeepSeek Harness（DSH）** | 通过 `@deepseek-ai/dsh-mcp-client` / MCP 配置接入 + `AGENTS.md` | `deepseek-harness` | 完整保留 DSH 自身人设与独立记忆本，同时首轮 `read_core_memory()` 即可知晓其他 AI 记下的用户近况 |
| **Claude Code / Claude Desktop** | MCP 配置 + `CLAUDE.md` | `claude-code` | 共享同一 `~/.our-live/` 根目录，跨 AI 检索与镜像册无缝接力 |
| **OpenAI Codex CLI** | `~/.codex/config.toml` + `AGENTS.md` | `codex` | 指向同一 `OUR_LIVE_HOME`，自动发现电脑里所有其他 AI 伙伴 |
| **Cursor / Windsurf / Cline / Cherry Studio** | 标准 JSON MCP 配置 + Rules | `cursor` 等 | 严守场景隔离，写代码零干扰 |
| **纯网页版 ChatGPT / DeepSeek 官网** | 浏览器无法启动本地 stdio 进程 | — | 建议使用本地客户端挂载，或手动同步 `core_memory.md` |

### 通用 MCP 配置示例（多个 AI 只需改最后两行身份变量）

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

**TOML**（OpenAI Codex CLI `~/.codex/config.toml`）：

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
## ✨ 共享根目录架构、权限隔离与数学模型

```mermaid
flowchart LR
    subgraph Root["全电脑统一根目录 ~/.our-live/"]
        Model["共享离线模型<br/>models/bge-small-zh-v1.5<br/>(23MB INT8 ONNX)"]
        A["AI 伙伴 A 日记本<br/>agents/gemini-antigravity/<br/>core_memory.md + memory.db"]
        B["AI 伙伴 B 日记本<br/>agents/deepseek-harness/<br/>core_memory.md + memory.db"]
        Portrait["共享成长镜像册<br/>portrait.md + portraits/<br/>(多 AI 署名永久归档)"]
    end

    AG["Antigravity (Gemini)"] -->|"可读可写 (R/W)"| A
    AG -.->|"严格只读串门 (SQLite mode=ro)"| B
    AG -->|"署名续写用户侧写"| Portrait

    DSH["DeepSeek Harness / Claude / Codex"] -->|"可读可写 (R/W)"| B
    DSH -.->|"严格只读串门 (SQLite mode=ro)"| A
    DSH -->|"署名续写用户侧写"| Portrait
```

### 核心数学模型

- **抗遗忘稳定度**（重要度 $I \in [1, 5]$、赫布回忆次数 $n$、情感锚点倍率 $\gamma_{\text{anchor}} = 1.6$）：
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
- **实时保留分**（距上次访问 $t$ 天，情感锚点附加柔和加权 $+0.08 \cdot e^{-t/S}$）：
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **跨 AI 联合混合检索分**（中文余弦底噪截断 `[0.45, 0.78] -> [0, 1]` + jieba Okapi BM25）：
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$
- **成长镜像册防单次打爆机制**：
  每次覆写自身 `core_memory.md` 计算文本差异率 $\Delta = 1 - \text{SequenceMatcher}(\text{old}, \text{new})$；仅当 $\Delta \ge 0.08$ 时有效更新轮次 $+1$（**单次调用上限严格为 $+1$**），杜绝单次重写触发多次画像。

---

<a id="manual-install"></a>
## 💻 开发者手动安装（命令行版）

环境要求：**Python 3.10+**。

```bash
# 1. 克隆仓库
git clone https://github.com/linzhong-ai/our-live.git
cd our-live

# 2A. Antigravity 用户（自动部署到 ~/.gemini/config/plugins/our-live 并接入 ~/.our-live）
python install.py --mirror modelscope

# 2B. 其他 AI 平台用户（指定该 AI 专属 ID 与署名，自动共享 ~/.our-live 根目录与离线模型）
python install.py --in-place --agent-id deepseek-harness --agent-name "DeepSeek Harness" --mirror modelscope
```
*(海外网络可省略 `--mirror modelscope`，脚本会自动优先尝试 HuggingFace，失败时自动切换 ModelScope。)*

---

<a id="mcp-tools"></a>
## 🧰 内置 14 大 MCP 工具与 2 个核心技能

| 工具名 | 权限范围 | 说明 |
| :--- | :---: | :--- |
| `remember` | 自身 R/W | 写入新记忆到自身海马体（支持 `category="anchor"` `1.6×` 加成），向量去重合并并返回 `sleep_status` |
| `recall_memory` | **跨 AI 联合** | ONNX 语义 + BM25 混合回忆，`scope="all"` 默认同时检索自身与全部伙伴（标注 `is_self` / `read_only`，仅强化自身记忆） |
| `list_memories` | 自身 / 跨 AI | 列出自身、指定伙伴（只读）或 `all` 合并的记忆列表，按实时保留分优先排序 |
| `list_agents` | **全局只读** | 列出 `~/.our-live/agents/` 下全部 AI 伙伴、读写权限、记忆数与最近活跃时间 |
| `read_peer_memories` | **伙伴只读** | 专职串门工具：聚合查看全部伙伴最新鲜活动态，或按 `agent_id` 查看指定伙伴日记与可选核心档案 |
| `update_memory` | 自身 R/W | 覆写更新自身已有记忆、刷新向量并重置审阅标记 |
| `forget_memory` | 自身 R/W | 默认归档至自身冷库，`hard_delete=True` 时彻底删除 |
| `read_core_memory` | 自身 + 伙伴摘要 | 读取自身 `core_memory.md`，自动零消耗归档自身过期琐事，同步返回双水位与**其他伙伴最新只读近况** |
| `update_core_memory` | 自身 R/W | 覆写精简后的自身核心记忆（2500 字软上限不截断），按实质变化率（≥ 8%，单次最多 +1）累加画像水位 |
| `sleep_consolidate` | 自身 R/W | 预览/执行自身海马体衰减归档，列出待晋升条目并在 `apply=True` 时重置睡眠水位 |
| `read_portrait` | 共享只读 | 读取 `~/.our-live/portrait.md` 最新页及水位；`include_history=True` 列出历代全部 AI 署名快照 |
| `update_portrait` | 共享署名写 | 执笔更新面向**用户本人**的成长镜像册，自动归档不可变快照并清零水位（支持 `OUR_LIVE_AGENT_NAME` 自动署名兜底） |
| `read_portrait_snapshot` | 共享只读 | 安全读取 `portraits/` 中任意历史时期或其他 AI 执笔的归档快照（路径穿越拦截） |
| `memory_stats` | 全局体检 | 查看自身身份、统计信息、同目录其他 AI 伙伴列表、睡眠水位与镜像册水位 |

### 配套 2 个技能
1. **`sleep-consolidate`（睡眠重放整理）**：整理并压缩自身海马体、蒸馏核心记忆、重置睡眠水位。
2. **`user-portrait`（成长镜像册共写）**：基于真实记忆为**用户本人**续写新一页带署名的流动侧写，并永久留存历史快照。

---

<a id="customization"></a>
## 🎨 个性化定制与参数调优（进阶扩展）

### 1. 免改代码的环境变量配置（在 MCP 配置的 `env` 中设置即可）

| 环境变量 | 默认值 | 作用与个性化玩法 |
| :--- | :---: | :--- |
| `OUR_LIVE_HOME` | `~/.our-live` | **全电脑统一共享根目录**（存放 `agents/`、`models/`、`portrait.md`、`portraits/`） |
| `OUR_LIVE_AGENT_ID` | `default` | 当前 AI 的专属日记本目录名（如 `gemini-antigravity`、`deepseek-harness`、`claude-code`） |
| `OUR_LIVE_AGENT_NAME` | 同 `AGENT_ID` | 当前 AI 的可读伙伴名与成长镜像册默认署名（如 `Gemini (Antigravity)`） |
| `OUR_LIVE_PEER_SESSION_TOP_K` | `3` | 开场与 `read_core_memory()` 透传其他 AI 伙伴只读近况的条数上限（设为 `0` 可关闭自动透传，仍可手动串门） |
| `OUR_LIVE_DATA_DIR` | *(留空)* | 仅当你希望把某个 AI **彻底隔离**在独立单目录（不参与多 AI 串门）时才需手动设置 |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | 核心皮层 `core_memory.md` 软上限提醒字数（不截断；设为 `0` 关闭提示） |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | 情感锚点（`anchor`）抗遗忘半衰期倍率 |
| `OUR_LIVE_SLEEP_WRITES` | `6` | 累计新写入多少条触发睡眠整理提醒 |
| `OUR_LIVE_SLEEP_PROMOTE` | `3` | 累计多少条待晋升高价值/情感锚点记忆触发睡眠提醒 |
| `OUR_LIVE_SLEEP_HIGH_WATERMARK` | `12` | 海马体活跃条数高水位阈值 |
| `OUR_LIVE_PORTRAIT_CORE_UPDATES` | `3` | 深层记忆累计实质更新多少轮触发成长镜像册更新提醒 |
| `OUR_LIVE_PORTRAIT_ANCHORS` | `4` | 新沉淀情感锚点数（配合 ≥ 1 轮深层更新）触发画像提醒 |
| `OUR_LIVE_PORTRAIT_MIN_CHANGE_RATIO` | `0.08` | 单次核心记忆修改的最小实质变化率（低于此比例不计数） |
| `OUR_LIVE_MODEL_DIR` | `~/.our-live/models/bge-small-zh-v1.5` | 自定义本地 ONNX 向量模型目录 |
| `OUR_LIVE_EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | 模型名称标识（换英文/多语模型时改名自动关闭中文前缀） |

### 2. 算法曲线与检索超参调优（修改 `server/config.py`）

| 参数名 | 默认值 | 作用说明 | 调优建议 |
| :--- | :---: | :--- | :--- |
| `BASE_STABILITY_DAYS` | `3.0` | 基础记忆半衰期（天） | 忘得更慢 → `5.0 ~ 7.0`；清理更快 → `1.5 ~ 2.0` |
| `IMPORTANCE_STABILITY_FACTOR` | `0.8` | 重要度（1～5）拉长半衰期系数 | 调大可拉大重要记忆与琐事的寿命差 |
| `ACCESS_STABILITY_FACTOR` | `0.5` | 赫布回忆强化系数 | 调大让常聊话题更长青 |
| `FORGET_THRESHOLD` | `0.25` | 自动归档遗忘线 | 调高（`0.35`）更积极归档；调低（`0.15`）留更久 |
| `SESSION_TOP_K` | `6` | 每次新对话自动注入的自身海马体条数 | 多项目并行可调至 `8 ~ 10`；省 Token 调至 `3 ~ 4` |
| `HYBRID_ALPHA` | `0.75` | 语义向量权重（其余为 BM25 词面） | 偏跨词意会保持 `0.75`；偏专有名词可降至 `0.60` |
| `SEMANTIC_NOISE_FLOOR` | `0.45` | 中文向量底噪截断线 | 召回偏严 → `0.42`；防误触发更严 → `0.48` |
| `RECALL_MIN_SCORE` | `0.24` | 最终综合得分截断线 | 越低越宽松，越高越严格 |
| `DUPLICATE_SIM_THRESHOLD` | `0.90` | 写入查重原地合并阈值 | 超过此相似度原地更新合并 |

---

<a id="structure-privacy"></a>
## 📁 仓库目录结构与隐私安全说明

```text
our-live/
├── plugin.json                    # Antigravity 插件清单（v1.3.0）
├── hooks.json                     # SessionStart 生命周期钩子配置
├── mcp_config.example.json        # v1.3.0 多 AI 共享根目录 MCP 配置模板
├── install.py                     # 跨平台一键安装、共享模型缓存与旧库无损迁移脚本
├── requirements.txt               # 精简 Python 依赖（仅 5 个包）
├── CHANGELOG.md                   # 完整版本更新日志
├── data/
│   ├── core_memory.example.md     # 长期核心记忆模板
│   └── portrait.example.md        # 成长镜像册示例模板
├── rules/
│   └── AGENTS.md                  # 防刻板印象、场景隔离、跨 AI 只读串门与成长镜像册准则
├── skills/
│   ├── sleep-consolidate/SKILL.md # 睡眠重放整理技能
│   └── user-portrait/SKILL.md     # 多 AI 署名共写用户成长镜像册技能
├── server/
│   ├── config.py                  # ~/.our-live 统一根目录、local_agent.json 与双级水位配置
│   ├── decay.py                   # 纯标准库艾宾浩斯遗忘 + 赫布强化 + 情感锚点加成
│   ├── embedder.py                # 离线 INT8 ONNX 中文向量推理引擎
│   ├── scoring.py                 # 跨 AI 联合 ONNX 语义 + jieba BM25 混合打分
│   ├── store.py                   # SQLite (WAL 自写 + mode=ro 只读串门) 与成长镜像册归档
│   ├── session_hook.py            # 纯标准库毫秒级 SessionStart 唤醒（含伙伴只读近况，零串人设）
│   └── memory_mcp.py              # 常驻标准 stdio MCP Server（14 大工具，全平台通用）
└── tests/
    └── verify_our_live.py         # 8 项端到端验证（含跨 AI 只读串门、零改写、防串人设检验）
```

### 隐私与安全说明
- 所有真实个人数据默认存放在你本机的 `~/.our-live/`（完全独立于代码仓库目录之外），仓库 `.gitignore` 亦屏蔽了旧版 `data/` 真实文件、`mcp_config.json`、`local_agent.json` 与 `.venv/`。
- 如 Fork 或二次开发，**切勿将任何个人记忆文件提交到公开仓库**。

### License
本项目采用 [MIT License](LICENSE) 开源，欢迎自由使用、修改与提交 PR。
