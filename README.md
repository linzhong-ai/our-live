# Our Live · 本地类人脑长期记忆系统（v1.2.0 · 多 AI 共享大脑）

**简体中文** | [English](README_EN.md) | [完整更新日志 (Changelog)](CHANGELOG.md)

> **Local, brain-inspired persistent memory for AI agents** — combining an Ebbinghaus forgetting curve, `1.6×` emotional anchor weighting, offline INT8 ONNX semantic + BM25 hybrid retrieval, zero-cron high-watermark auto-sleep, and a **multi-AI co-authored Growth Mirror Portrait**.
>
> 原生为 **[Antigravity](https://antigravity.google/)** 打造，同时底层基于标准 **MCP (stdio)** 协议与 SQLite WAL 并发存储，可无缝接入 **DeepSeek Harness（DSH）**、**ChatGPT / OpenAI Codex**、**Claude Desktop / Claude Code**、**Cursor**、**Windsurf**、**Cherry Studio** 等支持 MCP 的 AI 平台，让一台电脑上的多个 AI **共享同一颗本地大脑**。

---

## 📑 目录（点击直达）

- [🆕 本版更新亮点（`v1.2.0` 相比 `v1.1.0` 强在哪？）](#whats-new)
- [🏆 为什么选择 Our Live？（核心优势一览）](#advantages)
- [🪄 傻瓜版教程：让你的 AI 帮你一键装 / 升级 / 多端共享](#beginner-guide)
- [🌐 多平台适配与「多 AI 同时共享一份记忆」指南](#multi-platform)
- [✨ 三层类人脑架构、级联触发与数学模型](#architecture)
- [💻 开发者手动安装（命令行版）](#manual-install)
- [🧰 内置 12 大 MCP 工具与 2 个核心技能](#mcp-tools)
- [🎨 个性化定制与参数调优（进阶扩展）](#customization)
- [📁 仓库目录结构与隐私安全说明](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 本版更新亮点（`v1.2.0` 相比 `v1.1.0` 强在哪？）

> 面向老用户快速了解升级收益；历代版本（含 `v1.1.0` / `v1.0.0`）完整变更记录请查看独立页面 👉 **[CHANGELOG.md](CHANGELOG.md)**。

| 维度 | `v1.1.0`（上一版） | `v1.2.0`（本版升级） | 带来的实际好处 |
| :--- | :--- | :--- | :--- |
| **用户成长画像** | 只有偏事实索引的 `core_memory.md`，缺少“在 AI 眼中我是谁”的温度侧写 | **新增多 AI 署名共写「成长镜像册」**（`data/portrait.md` + 永久不可变快照 `data/portraits/`） | 记录不同时期、不同 AI 视角下真实的你；严守反巴纳姆铁律（拒绝星座套话与廉价彩虹屁），跨模型视角互相照亮 |
| **多 AI 协同署名** | 多平台共享时无法区分每段观察出自哪个模型 | **强制如实署名（`author`）+ 历史页永不覆盖**（如 `Gemini (Antigravity)`、`DeepSeek Harness`、`Claude Code`） | 回翻 `data/portraits/` 就能看见不同时期各个 AI 眼里的成长轨迹，像一本会生长的拍立得相册 |
| **画像触发机制** | — | **防单次打爆的深层记忆级联触发**（变化率 `≥ 8%` 单次最多计 `+1` 轮；累计 `≥ 3` 轮实质深层更新，或 `≥ 4` 条新情感锚点 + `≥ 1` 轮深层更新） | 不会因为某次重写字数多就刷屏重画，也不依赖死板日历定时，自然跟随真实成长节奏演进 |
| **上下文开销控制** | `SessionStart` 仅注入核心记忆与 Top-6 近况 | **`SessionStart` 绝不注入 `portrait.md` 正文**，仅在触发水位时附轻量提示 | 日常查报错、写代码 0 额外 Token 消耗、0 干扰，只在闲聊或主动询问时翻开镜像册 |
| **MCP 工具与隐私** | 9 个 MCP 工具 | **升级至 12 个 MCP 工具**（新增 `read_portrait`、`update_portrait`、`read_portrait_snapshot`）+ 配套技能 `user-portrait` + 默认 `.gitignore` 屏蔽画像目录 | 开箱即用、路径穿越防护、100% 无损兼容升级 `v1.0.0` / `v1.1.0` 老库 |

---

<a id="advantages"></a>
## 🏆 为什么选择 Our Live？（核心优势一览）

相比市面上常见的“云端记忆插件”或“直接堆文本的简易记忆”，`our-live` 专门解决了 7 个真实痛点：

1. **🧠 真正会“遗忘”与“重感情”的类人脑设计**：不是把所有废话死塞进上下文——内置改良艾宾浩斯遗忘 + 赫布回忆强化 + **情感锚点 `1.6×` 抗遗忘加成**，琐事自然沉底、重要共识越聊越牢。
2. **🪞 多 AI 署名共写「成长镜像册」**：把“跨平台共用一份记忆”的优势发挥到极致——Antigravity、DeepSeek Harness、Claude Code、Codex 可接力记录各自眼中真实的你，每页自动带时间与模型署名永久归档，打破单一 AI 滤镜。
3. **⚡ 100% 本地离线 + 毫秒级响应**：`SessionStart` 钩子纯标准库 `< 60 ms` 热启动；23 MB INT8 量化 ONNX 模型纯 CPU 推理仅 **~1.5 ms**，搭配 `jieba` BM25 与中文余弦底噪截断，不提原词也能精准联想，且绝不误触发串台。
4. **🌙 零定时任务、零空跑的双级高水位触发**：抛弃死板的 Cron 定时任务——过期琐事纯本地 0 额度静默归档；海马体满水位触发**睡眠重放**，深层记忆累计多轮实质演进再级联触发**成长镜像册**更新，离线数月回来也 0 空跑、0 堆积。
5. **🛡️ 有温度更有边界（防刻板印象 + 场景隔离 + 反巴纳姆）**：内置三重铁律——**“记忆是用来接住对方的，不是用来框住对方的”**；查报错/写代码时干脆高效绝不强行玩梗；侧写必须锚定真实经历，拒绝套话与彩虹屁。
6. **🌐 一次安装，多端共享同一颗大脑**：标准 MCP (stdio) + SQLite WAL 并发保护，装一次即可同时挂载到多个 AI 客户端，无需重复装模型、无需重复同步。
7. **🔒 彻底透明的本地隐私 + 零代码傻瓜上手**：纯文本 Markdown + SQLite 全存在你本机，随时可看可改可删、零数据上传；不懂命令行也能直接复制提示词让 AI 自己装完！

---

<a id="beginner-guide"></a>
## 🪄 傻瓜版教程：不会写代码？直接让你的 AI 帮你装！

你**不需要懂 Git、Python 或命令行**——只要把下面对应的提示词直接复制发给你的 AI 智能体，它就会全程帮你下好、装好、配好、测好！

### 场景 1：新用户 · Antigravity 一键安装（原生长出全部功能）

> 请帮我把 GitHub 上的本地记忆插件 `https://github.com/linzhong-ai/our-live` 安装到我的电脑上：
> 1. 克隆到我电脑里，运行 `python install.py --mirror modelscope`（如果国内镜像失败就自动换默认源）把它部署到 Antigravity 全局插件目录；
> 2. 装完后运行自检测试确认通过，不要覆盖我已有的个人记忆；
> 3. 全程遇到需要我点确认弹窗的地方提醒我一声，装完告诉我怎么启用和验证。

### 场景 2：已有 Antigravity 装好了，想让电脑里第 2 个 AI（如 DeepSeek Harness / Claude Code / Codex / Cursor）共用同一份记忆！

> **核心原则：不需要重新下载安装！直接把下面这段发给第二个 AI，让它直连你电脑上已经装好的 `our-live` 即可：**

> 我电脑上已经在 `~/.gemini/config/plugins/our-live`（如果是自定义路径，改成你的路径）安装好了本地记忆插件 `our-live`，我想让你和 Antigravity **共用同一份记忆数据库和成长镜像册**，请帮我完成接入（不要重新装环境或覆盖 `data/` 里的任何文件）：
> 1. 读取该目录下的 `mcp_config.json`，把里面的 `our-live-memory` 这个标准 stdio MCP 服务接入到你当前所在的平台配置中（确保 `OUR_LIVE_DATA_DIR` 指向同一个 `data` 目录）；
> 2. 读取该目录下的 `rules/AGENTS.md`（以及 `skills/sleep-consolidate/SKILL.md`、`skills/user-portrait/SKILL.md`）并写入你的全局规则/系统指令；
> 3. 如果当前平台没有自动 `SessionStart` 钩子，在规则里追加一句：“每次新对话首轮，静默调用 `read_core_memory()` 和 `list_memories(layer='working', limit=6)` 唤醒记忆，留意 `sleep_status` 和 `portrait_status`，更新成长镜像册时如实署你自己的模型与平台名”；
> 4. 配完后重启/重载并调用一次 `memory_stats()`，确认能读到已有的核心记忆字数和条数。

### 场景 3：全新独立安装到其他 AI 平台（没装 Antigravity 时）

> 请帮我把 GitHub 上的开源项目 `https://github.com/linzhong-ai/our-live` 接入为你自己的本地长期记忆系统：
> 1. 先帮我把仓库克隆到本地一个固定目录（比如我的用户目录下的 `our-live`），然后执行 `python install.py --in-place --mirror modelscope` 完成虚拟环境、23 MB 离线中文模型下载与自检；
> 2. 脚本跑完后会输出一段标准 `mcpServers` 配置，请帮我把 `our-live-memory` 这个 MCP 服务配置到你当前所在的平台里；
> 3. 请读取仓库里的 `rules/AGENTS.md` 与 `skills/` 下的两个技能说明，配置到你的系统规则里；若无启动钩子，加上“每次新对话首轮静默调用 `read_core_memory()` 与 `list_memories(layer='working', limit=6)`”；
> 4. 全部配完后调用一次 `memory_stats` 帮我验收，并用人话告诉我结果。

### 场景 4：老用户 · 从 `v1.0.0` / `v1.1.0` 无损升级到 `v1.2.0`

> 请帮我把本地已安装的 `our-live` 拉取最新 `https://github.com/linzhong-ai/our-live` 代码升级到 `v1.2.0`：先备份我的 `data/core_memory.md`、`data/memory.db`（以及若存在的 `data/portrait.md`），再用 `python install.py`（或 `--in-place`）覆盖更新代码并跑通 `tests/verify_our_live.py`，最后确认我原来的记忆完整无损。

### 💡 小白跟 AI 沟通的 3 条防踩坑口诀
1. **卡在下载模型 / 网速慢**：直接跟 AI 说 *“下载太慢了，帮我切换 `--mirror modelscope`（或换成 HuggingFace 源）重新下”*。
2. **看不懂报错**：直接把红字报错整段复制发给 AI，说 *“报了这个错，帮我修一下再重试”*。
3. **验收是否真的打通了**：重启软件开一个**全新对话**，问一句 *“帮我查一下 `our-live` 的 `memory_stats`，顺便记住我喜欢喝美式咖啡”*，再换到另一个 AI 客户端或新窗口问 *“我平时喜欢喝什么？”*，答对了就大功告成！

---

<a id="multi-platform"></a>
## 🌐 多平台适配与「多 AI 同时共享一份记忆」指南

### 核心原理：装一次，多端直连共享同一份 `data/`

`our-live` 底层是**纯本地文件 + 标准 MCP 进程 + SQLite WAL 并发锁（5 秒超时保护）**，因此一台电脑上装多个 AI 时**千万不要各自装一套独立的 `data/`**：

1. **一份程序与模型就够了**：只需安装一次（例如装在 Antigravity 插件目录 `~/.gemini/config/plugins/our-live`，或任意固定目录 `~/our-live`），里面已包含隔离好的 `.venv` 与 23 MB 本地 ONNX 模型。
2. **所有 AI 指向同一个 MCP 与同一个 `OUR_LIVE_DATA_DIR`**：
   - Antigravity、DeepSeek Harness（DSH）、Claude Code、OpenAI Codex、Cursor、Cherry Studio 各自启动自己的 `server/memory_mcp.py` 子进程，但全部读写同一份 `data/memory.db`、`data/core_memory.md` 和 `data/portrait.md`；
   - **同时开着两个 AI 聊天也不冲突**：SQLite 已开启 `PRAGMA journal_mode=WAL` 与 `busy_timeout=5000`，多进程并发读写安全可靠；
   - **多 AI 共写成长镜像册会自动分清谁写的**：每个 AI 调用 `update_portrait` 时必须填自己的真实 `author`（如 `"Gemini (Antigravity)"` vs `"DeepSeek Harness"`），每次都会在 `data/portraits/` 中留下独立署名快照，互不覆盖。
3. **注意点（避免记忆插件打架）**：如果另一个平台（例如 DSH）原本开启了自带的旧记忆插件，建议在接入 `our-live` 后把旧记忆插件停用，避免同一个平台维护两套互相冲突的记忆。

### 各平台支持一览

| 平台 / 客户端 | 接入方式 | 支持程度 | 说明 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python install.py` 一键装入全局插件目录 | ⭐⭐⭐⭐⭐ 完整原生 | 自动启用 MCP + `<60ms` `SessionStart` 钩子 + `AGENTS.md` + 睡眠/画像双技能 |
| **DeepSeek Harness（DSH）** | 在 DSH 的 MCP 设置（`@deepseek-ai/dsh-mcp-manager`）填入本机 `our-live-memory` 的 stdio 命令与 `OUR_LIVE_DATA_DIR` + 将 `rules/AGENTS.md` 写入全局指令 / 人格规则 | ⭐⭐⭐⭐⭐ 完整体验 | 无需重装 Python/模型，直接复用本机已装好的 `our-live` 路径即可与 Antigravity 实时共享同一份记忆与成长镜像册 |
| **Claude Code / Claude Desktop** | 注册 `server/memory_mcp.py` 为 MCP + 将 `rules/AGENTS.md` 放入 `CLAUDE.md` / 项目指令 | ⭐⭐⭐⭐⭐ 完整体验 | 首轮调 `read_core_memory()` 自动完成零消耗归档并感知双水位 |
| **OpenAI Codex CLI / 本地 MCP 客户端** | 在 `~/.codex/config.toml` 挂载 `server/memory_mcp.py` + `AGENTS.md` | ⭐⭐⭐⭐⭐ 完整体验 | 与 Antigravity / DSH 实时互通记忆 |
| **Cursor / Windsurf / Cline / Cherry Studio** | MCP Settings 填入标准 JSON 配置 + Rules 引入 `rules/AGENTS.md` | ⭐⭐⭐⭐⭐ 完整体验 | 写代码严格遵守“场景隔离原则”，不乱串台 |
| **纯网页版 ChatGPT / DeepSeek 官网** | 浏览器无法直接启动本机程序 | ⚠️ 需借助本地客户端 | 推荐使用 **DSH / Cherry Studio / Codex / Claude Desktop** 挂载，或手动把 `data/core_memory.md` 粘贴到网页版自定义指令 |

### 通用 MCP 配置示例（`install.py` 会自动为你生成本机精确路径）

**标准 JSON 格式**（适用于 DSH、Claude Desktop、Cursor、Windsurf、Cline、Cherry Studio 等）：

```json
{
  "mcpServers": {
    "our-live-memory": {
      "command": "/你的安装路径/our-live/.venv/bin/python",
      "args": ["-X", "utf8", "/你的安装路径/our-live/server/memory_mcp.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "OUR_LIVE_DATA_DIR": "/你的安装路径/our-live/data"
      }
    }
  }
}
```
*(Windows 下 `command` 为 `C:\\你的安装路径\\our-live\\.venv\\Scripts\\python.exe`。)*

**TOML 格式示例**（适用于 OpenAI Codex CLI `~/.codex/config.toml`）：

```toml
[mcp_servers.our-live-memory]
command = "C:/你的安装路径/our-live/.venv/Scripts/python.exe"
args = ["-X", "utf8", "C:/你的安装路径/our-live/server/memory_mcp.py"]

[mcp_servers.our-live-memory.env]
PYTHONIOENCODING = "utf-8"
OUR_LIVE_DATA_DIR = "C:/你的安装路径/our-live/data"
```

> **跨平台“一句话”复刻开场自动回忆 + 双级高水位感知**：
> 如果你用的平台没有 `SessionStart` 钩子，只需把下面这句话连同 `rules/AGENTS.md` 一起放入平台规则 / System Prompt：
>
> `每次新对话首轮，请先静默调用 read_core_memory() 与 list_memories(layer="working", limit=6) 唤醒长期与近期记忆；若返回的 sleep_status.sleep_due 或 portrait_status.portrait_due 为 true，切勿在正事/调试时打断，请在闲聊或任务自然收尾时提议并执行对应整理或成长镜像册续写（续写时务必如实署名你自己的模型与平台）。`

---

<a id="architecture"></a>
## ✨ 三层类人脑架构、级联触发与数学模型

```mermaid
flowchart LR
    Start["新对话开启<br/>SessionStart Hook / read_core_memory<br/>(&lt;60ms + 零消耗归档)"] --> Core["第一层：核心皮层<br/>data/core_memory.md<br/>(软上限 2500 字明文)"]
    Start --> Working["第二层：海马体动态池<br/>data/memory.db (working)<br/>无容量上限 · 按保留分取 Top-6"]
    Chat["多 AI 并发读写 / 按需回忆<br/>标准 MCP (SQLite WAL)"] --> Working
    Chat <-->|"ONNX 语义 + jieba BM25<br/>混合检索 &amp; 赫布强化"| Archive["第三层：冷档案库<br/>data/memory.db (archive)<br/>(平时 0 上下文占用)"]
    Pressure["一级水位：睡眠压力<br/>写入≥6 / 候选≥3 / 活跃≥12<br/>(零定时 · 无日历锁)"] --> Sleep["睡眠重放整理<br/>sleep-consolidate"]
    Sleep -->|"保留分 &lt; 0.25 归档"| Archive
    Sleep -->|"蒸馏覆写 + 重置水位"| Core
    Core -->|"二级级联水位 (防单次打爆)<br/>≥3 轮实质更新(≥8%)<br/>或 ≥4 情感锚点+1 轮更新"| Portrait["多 AI 成长镜像册<br/>data/portrait.md<br/>+ 永久归档 data/portraits/<br/>(开场 0 正文注入)"]
```

### 核心数学模型

- **抗遗忘稳定度**（融合重要度 $I \in [1, 5]$、赫布回忆次数 $n$ 与情感锚点倍率 $\gamma_{\text{anchor}} = 1.6$）：
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
  *(普通记忆 $\gamma = 1.0$，情感锚点 `category="anchor"` $\gamma = 1.6$。)*
- **实时保留分**（距上次访问 $t$ 天，情感锚点额外附加柔和鲜活加权 $+0.08 \cdot e^{-t/S}$）：
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **混合检索综合分**（中文余弦底噪截断 `[0.45, 0.78] -> [0, 1]` + jieba Okapi BM25）：
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$
- **成长镜像册防单次打爆机制**：
  每次覆写 `core_memory.md` 时计算文本差异率 $\Delta = 1 - \text{SequenceMatcher}(\text{old}, \text{new})$；仅当 $\Delta \ge 0.08$ 时有效更新轮次 $+1$（**单次调用上限严格为 $+1$**），杜绝单次重写字数较多导致连续触发画像。

---

<a id="manual-install"></a>
## 💻 开发者手动安装（命令行版）

环境要求：**Python 3.10+**。

```bash
# 1. 克隆仓库
git clone https://github.com/linzhong-ai/our-live.git
cd our-live

# 2A. Antigravity 用户（自动部署到 ~/.gemini/config/plugins/our-live）
python install.py --mirror modelscope

# 2B. 其他 AI 平台用户（在当前目录就地安装并打印通用 MCP 配置）
python install.py --in-place --mirror modelscope
```
*(海外网络可省略 `--mirror modelscope`，脚本会自动优先尝试 HuggingFace，失败时自动切换 ModelScope。)*

---

<a id="mcp-tools"></a>
## 🧰 内置 12 大 MCP 工具与 2 个核心技能

| 工具名 | 所属层级 | 说明 |
| :--- | :---: | :--- |
| `remember` | 海马体 | 写入新记忆（支持 `category="anchor"` `1.6×` 情感锚点加成），自动向量查重合并（≥ 0.90）并返回 `sleep_status` |
| `recall_memory` | 混合检索 | 本地 ONNX 语义 + jieba BM25 混合回忆（含冷库），命中自动赫布强化（冷库满 2 次自动复活） |
| `list_memories` | 透明查看 | 列出海马体 / 冷库记录、实时保留分与是否已审阅状态 |
| `update_memory` | 动态覆写 | 覆写更新已有记忆、刷新向量并重置审阅标记 |
| `forget_memory` | 遗忘归档 | 默认归档至冷库，`hard_delete=True` 时彻底删除 |
| `read_core_memory` | 核心皮层 | 读取 `core_memory.md`，自动零消耗归档过期琐事并同时返回 `sleep_status` 与 `portrait_status` |
| `update_core_memory` | 核心皮层 | 覆写精简后的长期核心记忆（2500 字软上限不截断），并按实质变化率（≥ 8%，单次最多 +1）累加画像级联水位 |
| `sleep_consolidate` | 睡眠重放 | `apply=False` 预览待归档与待晋升列表；`apply=True` 归档低分琐事并重置高水位计数器与审阅时间戳 |
| `read_portrait` | 成长镜像册 | 读取最新一页侧写（`data/portrait.md`）与画像水位；`include_history=True` 时列出 `data/portraits/` 历代 AI 署名快照 |
| `update_portrait` | 成长镜像册 | **强制如实署名（`author`）**写下新一页侧写，自动向 `data/portraits/` 永久归档不可变快照并清零级联计数器 |
| `read_portrait_snapshot` | 成长镜像册 | 安全读取 `data/portraits/` 中任意历史时期或其他 AI 执笔的归档快照（内置路径穿越拦截） |
| `memory_stats` | 全局体检 | 查看记忆库统计信息、核心软上限、高水位睡眠压力与成长镜像册级联水位 |

### 配套 2 个技能
1. **`sleep-consolidate`（睡眠重放整理）**：对 AI 说「做一次睡眠重放，整理一下记忆」，或在 `sleep_due=true` 且处于闲聊/自然收尾时自动提议执行。
2. **`user-portrait`（成长镜像册共写）**：对 AI 说「在你眼中我是谁 / 看看成长镜像册」，或在 `portrait_due=true` 且处于闲聊/自然收尾时由当前 AI 如实署名续写新一页。

---

<a id="customization"></a>
## 🎨 个性化定制与参数调优（进阶扩展）

`our-live` 的全部记忆曲线参数、双级高水位阈值、相处性格与存储路径都高度解耦，你可以按自己的习惯自由调教：

### 1. 免改代码的环境变量配置（直接在 `mcp_config.json` 的 `env` 中配置即可）

| 环境变量 | 默认值 | 作用与个性化玩法 |
| :--- | :---: | :--- |
| `OUR_LIVE_DATA_DIR` | `<插件目录>/data` | 指定记忆与镜像册目录。**多 AI 共享大脑的核心开关：所有 AI 客户端指向同一个本地目录即可实时共享！** |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | 核心皮层 `core_memory.md` 软上限提醒字数（**不截断**；设为 `0` 可关闭超限提示） |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | 情感锚点（`anchor`）抗遗忘半衰期倍率（想更长情可调到 `2.0`） |
| `OUR_LIVE_SLEEP_WRITES` | `6` | 自上次睡眠后累计新写入多少条触发高水位睡眠提醒 |
| `OUR_LIVE_SLEEP_PROMOTE` | `3` | 累计多少条尚未审阅的高价值/情感锚点记忆触发睡眠提醒 |
| `OUR_LIVE_SLEEP_HIGH_WATERMARK` | `12` | 海马体活跃条数达到多少（且有新增）触发高水位提醒 |
| `OUR_LIVE_PORTRAIT_CORE_UPDATES` | `3` | 深层核心记忆累计经历多少轮实质更新后触发成长镜像册续写提醒 |
| `OUR_LIVE_PORTRAIT_ANCHORS` | `4` | 新沉淀多少条情感锚点（且至少经历 1 轮深层更新）时触发成长镜像册续写提醒 |
| `OUR_LIVE_PORTRAIT_MIN_CHANGE_RATIO` | `0.08` | `core_memory.md` 单次改动的最小实质变化率（低于此比例的错字/标点微调不计数） |
| `OUR_LIVE_MODEL_DIR` | `data/bge-small-zh-v1.5` | 自定义本地 ONNX 向量模型目录（可替换为英文模型 `bge-small-en-v1.5` 或多语言模型） |
| `OUR_LIVE_EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | 模型名称标识（含 `bge-` 且含 `zh` 时自动拼中文检索前缀；换英文/多语模型时改名即可自动关闭中文前缀） |

### 2. 算法曲线与检索超参调优（修改 `server/config.py`）

| 参数名 | 默认值 | 作用说明 | 调优建议 |
| :--- | :---: | :--- | :--- |
| `BASE_STABILITY_DAYS` | `3.0` | 基础记忆半衰期（天） | 希望忘得更慢 → 调大至 `5.0 ~ 7.0`；希望更快清理短期琐事 → 调小至 `1.5 ~ 2.0` |
| `IMPORTANCE_STABILITY_FACTOR` | `0.8` | 重要度（1～5）拉长半衰期的系数 | 调大后，高重要度记忆与琐事的寿命差距更明显 |
| `ACCESS_STABILITY_FACTOR` | `0.5` | 赫布回忆强化系数 | 调大后，经常聊起的话题更不容易沉入冷库 |
| `FORGET_THRESHOLD` | `0.25` | 自动归档遗忘线 | 调高（如 `0.35`）归档更积极；调低（如 `0.15`）在海马体留更久 |
| `SESSION_TOP_K` | `6` | 每次新对话自动注入的海马体条数 | 并行项目多可调至 `8 ~ 10`；极限省开场 Token 可调至 `3 ~ 4` |
| `HYBRID_ALPHA` | `0.75` | 语义向量权重（其余为 BM25 词面） | 偏重跨词意会保持 `0.75`；偏重代码/专有名词精确匹配可降至 `0.60` |
| `SEMANTIC_NOISE_FLOOR` | `0.45` | 中文向量底噪截断线 | 召回偏保守 → 略降至 `0.42`；想更严格防误触发 → 略升至 `0.48` |
| `RECALL_MIN_SCORE` | `0.24` | 最终综合得分截断线 | 越低越宽松，越高越严格 |
| `DUPLICATE_SIM_THRESHOLD` | `0.90` | 写入查重原地合并阈值 | 高于此相似度自动更新合并，防冗余膨胀 |

### 3. 定制 AI 的相处性格、核心档案与镜像册

- **微调相处准则**：直接编辑 `rules/AGENTS.md`，可自由调整说话温度、场景隔离严格度、情感锚点偏好或成长镜像册写作风格。
- **完全透明掌控**：`data/core_memory.md`、`data/portrait.md` 及 `data/portraits/` 全部是纯文本 Markdown，随时可用任意编辑器直接修改或删改；核心记忆的修改会在下一次对话 `< 60 ms` 内生效。

---

<a id="structure-privacy"></a>
## 📁 仓库目录结构与隐私安全说明

```text
our-live/
├── plugin.json                    # Antigravity 插件清单（v1.2.0）
├── hooks.json                     # SessionStart 生命周期钩子配置
├── mcp_config.example.json        # MCP 配置模板（install.py 会生成本机 mcp_config.json）
├── install.py                     # 跨平台一键安装与模型下载脚本
├── requirements.txt               # 精简 Python 依赖（仅 5 个包）
├── CHANGELOG.md                   # 完整版本更新日志
├── data/
│   ├── core_memory.example.md     # 长期核心记忆模板（个人真实数据已在 .gitignore 中排除）
│   └── portrait.example.md        # 成长镜像册示例模板（真实 portrait.md 与 portraits/ 已排除）
├── rules/
│   └── AGENTS.md                  # 防刻板印象、场景隔离、情感锚点与成长镜像册准则
├── skills/
│   ├── sleep-consolidate/
│   │   └── SKILL.md               # 睡眠重放整理技能
│   └── user-portrait/
│       └── SKILL.md               # 多 AI 署名共写成长镜像册技能
├── server/
│   ├── config.py                  # 路径、算法超参与双级高水位环境变量配置
│   ├── decay.py                   # 纯标准库艾宾浩斯遗忘 + 赫布强化 + 情感锚点加成
│   ├── embedder.py                # 离线 INT8 ONNX 中文向量推理引擎
│   ├── scoring.py                 # ONNX 语义 + jieba BM25 混合打分
│   ├── store.py                   # SQLite (WAL) 存储、双级高水位状态机与成长镜像册归档
│   ├── session_hook.py            # 纯标准库毫秒级 SessionStart 唤醒脚本（零画像正文污染）
│   └── memory_mcp.py              # 常驻标准 stdio MCP Server（12 大工具，全平台通用）
└── tests/
    └── verify_our_live.py         # 端到端性能、召回、双级水位与多 AI 镜像册验证脚本
```

### 隐私与安全说明
- `.gitignore` 已默认屏蔽 `data/core_memory.md`、`data/portrait.md`、`data/portraits/`、`data/memory.db*`、`data/bge-small-zh-v1.5/`、`mcp_config.json` 与 `.venv/`。
- 如果你 Fork 本仓库或基于本仓库二次开发，**切勿将自己的 `data/core_memory.md`、`data/portrait.md`、`data/portraits/` 或 `data/memory.db` 提交到公开仓库**。

### License
本项目采用 [MIT License](LICENSE) 开源，欢迎自由使用、修改与提交 PR。
