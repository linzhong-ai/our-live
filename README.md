# Our Live · 本地类人脑长期记忆系统（支持 Antigravity 及全平台 MCP 智能体）

**简体中文** | [English](README_EN.md)

> **Local, brain-inspired persistent memory for AI agents** — combining an Ebbinghaus forgetting curve, Hebbian recall reinforcement, offline INT8 ONNX Chinese semantic + BM25 hybrid retrieval, and sleep consolidation.
>
> 原生为 **[Antigravity](https://antigravity.google/)** 打造，同时底层基于标准 **MCP (stdio)** 协议，可轻松接入 **DeepSeek（Harness / Cline / Cherry Studio 等本地 Agent）**、**ChatGPT / OpenAI Codex**、**Claude Desktop / Claude Code**、**Cursor**、**Windsurf** 等所有支持 MCP 的 AI 平台。

---

## 🪄 傻瓜版教程：不会写代码？直接让你的 AI 帮你装！

你**不需要懂 Git、Python 或命令行**——只要你手里已经有一个能帮你操作电脑或执行命令的 AI 智能体，直接把下面对应的“指令话术”复制发给它，它就会全程帮你下好、装好、配好、测好！

### 场景 1：你用的是 Antigravity（最省心，一键原生长出全部功能）

直接复制下面整段话发给 Antigravity：

> 请帮我把 GitHub 上的本地记忆插件 `https://github.com/linzhong-ai/our-live` 安装到我的电脑上：
> 1. 克隆到我电脑里，运行 `python install.py --mirror modelscope`（如果国内镜像失败就自动换默认源）把它部署到 Antigravity 全局插件目录；
> 2. 装完后运行自检测试确认通过，不要覆盖我已有的个人记忆；
> 3. 全程遇到需要我点确认弹窗的地方提醒我一声，装完告诉我怎么启用和验证。

### 场景 2：你用的是其他 AI 平台（DeepSeek 本地 Harness / Codex / Claude Code / Cursor / Windsurf / Cline 等）

直接复制下面整段话发给你的 AI 智能体：

> 请帮我把 GitHub 上的开源项目 `https://github.com/linzhong-ai/our-live` 接入为你自己的本地长期记忆系统：
> 1. 先帮我把仓库克隆到本地一个固定目录（比如我的用户目录下的 `our-live`），然后执行 `python install.py --in-place --mirror modelscope` 完成虚拟环境、23 MB 离线中文模型下载与自检；
> 2. 脚本跑完后会输出一段标准 `mcpServers` 配置，请帮我把 `our-live-memory` 这个 MCP 服务配置到你当前所在的平台里；
> 3. 请读取仓库里的 `rules/AGENTS.md` 作为我们的记忆相处准则；如果当前平台不支持自动启动钩子，请你在规则里加上一条：“每次新对话开始时，先静默调用 `read_core_memory()` 和 `list_memories(layer='working', limit=6)` 唤醒我的长期和近期记忆”；
> 4. 全部配完后调用一次 `memory_stats` 帮我验收，并用人话告诉我结果。

### 💡 小白跟 AI 沟通的 3 条防踩坑口诀
1. **卡在下载模型 / 网速慢**：直接跟 AI 说 *“下载太慢了，帮我切换 `--mirror modelscope`（或换成 HuggingFace 源）重新下”*。
2. **看不懂报错**：千万别慌，直接把红字报错整段复制发给 AI，说 *“报了这个错，帮我修一下再重试”*。
3. **验收是否真的装好了**：重启一下你的 AI 软件，开一个**全新的对话**，问它一句：
   - *“帮我查一下 `our-live` 的 `memory_stats`，顺便记住我喜欢喝美式咖啡。”*
   - 如果它能成功返回记忆库状态并写入，再开一个新对话问它 *“我平时喜欢喝什么？”*，它能自然答出来就彻底大功告成了！

---

## 🌐 多平台适配说明（Antigravity / DeepSeek / ChatGPT / Claude / Cursor 等）

`our-live` 由三部分解耦组成：**① MCP 记忆引擎（`server/memory_mcp.py`）**、**② 相处准则（`rules/AGENTS.md`）**、**③ 开场唤醒钩子（`server/session_hook.py`）**，不同平台按能力无缝适配：

| 平台 / 客户端 | 接入方式 | 支持程度 | 说明 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python install.py` 一键装入全局插件目录 | ⭐⭐⭐⭐⭐ 完整原生 | 自动启用 MCP + `SessionStart` 毫秒级注入 + `AGENTS.md` 准则 + 睡眠重放技能 |
| **Claude Code / Claude Desktop** | 注册 `server/memory_mcp.py` 为 MCP + 将 `rules/AGENTS.md` 放入 `CLAUDE.md` / 项目指令 | ⭐⭐⭐⭐⭐ 完整体验 | Claude Code 也可在 hooks 中挂 `session_hook.py`，或用开场指令自动唤醒 |
| **DeepSeek + 本地 Agent / Harness**（如 DeepSeek Harness、Cline、Roo Code、Cherry Studio、OpenClaw 等） | 在客户端 MCP 设置中填入标准 stdio 配置 + 将 `rules/AGENTS.md` 加入系统提示词/规则 | ⭐⭐⭐⭐⭐ 完整体验 | 本地运行、零数据上传；支持 Hooks 的 Harness 可直接挂 `session_hook.py` |
| **OpenAI Codex CLI / 支持本地 MCP 的 ChatGPT 客户端** | 在 `~/.codex/config.toml` 或客户端 MCP 设置中挂载 `server/memory_mcp.py` + `AGENTS.md` | ⭐⭐⭐⭐⭐ 完整体验 | 复用同一份本地 `data/` 目录，甚至可以和 Antigravity 共享记忆库！ |
| **Cursor / Windsurf** | MCP Settings 填入 `mcp_config.json` + `.cursorrules` / Rules 引入 `rules/AGENTS.md` | ⭐⭐⭐⭐⭐ 完整体验 | 写代码自动遵守“场景隔离原则”，不乱串台 |
| **纯网页版 ChatGPT / DeepSeek 官网** | 浏览器无法直接启动本机程序 | ⚠️ 需借助本地客户端 | 推荐使用 **Cherry Studio / Codex / Claude Desktop / DeepSeek 本地 Harness** 挂载本插件，或手动把 `data/core_memory.md` 粘贴到网页版“自定义指令”中 |

### 通用 MCP 配置示例（`install.py` 会自动为你生成本机精确路径）

**标准 JSON 格式**（适用于 Claude Desktop、Cursor、Windsurf、Cline、Cherry Studio、多数 Agent Harness）：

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

> **跨平台“一句话”复刻开场自动回忆**：
> 如果你用的平台没有 Antigravity 的 `SessionStart` 自动钩子，只需把下面这句话追加到平台规则 / System Prompt（连同 `rules/AGENTS.md` 一起）即可达到一模一样的效果：
>
> `每次新对话首轮，请先静默调用 read_core_memory() 与 list_memories(layer="working", limit=6) 了解长期核心记忆与近期鲜活动态。`

> **进阶玩法 · 多 AI 共享同一个记忆库**：
> 只要在不同平台（比如 Antigravity + Codex + DeepSeek Harness）的 MCP 配置里，把环境变量 `OUR_LIVE_DATA_DIR` 指向**同一个本地 `data/` 文件夹**，你的多个 AI 就能共享同一份不断成长的本地记忆（SQLite 已开启 WAL 并发模式）！

---

## 核心特性

- **三层类人脑架构**：长期核心皮层（明文 Markdown）+ 海马体动态池（SQLite）+ 冷档案库（零常驻上下文占用）。
- **毫秒级启动零卡顿**：`SessionStart` 钩子仅依赖 Python 标准库，新对话开启时 `< 60 ms` 完成核心记忆与鲜活近况注入。
- **纯离线中文语义 + BM25 混合检索**：基于 `onnxruntime` 运行量化版 `bge-small-zh-v1.5`（约 23 MB，纯 CPU 单次热推理 ~2 ms），支持跨词联想，并内置余弦底噪截断防串台。
- **改良艾宾浩斯遗忘 + 赫布强化**：重要度越高、被反复回忆越多的记忆衰减越慢；久未提及的琐事在“睡眠重放”中自动沉入冷库，强线索下仍可重新唤起。
- **两项核心相处准则**（内置于 `rules/AGENTS.md`）：
  1. **防刻板印象最高铁律**：记忆是用来接住对方的，不是用来框住对方的；永远以当下此刻的真实表达为准。
  2. **场景隔离原则**：查报错、写代码、配工具时干脆高效，不强行引用闲聊记忆或玩无关的梗。
- **100% 本地透明隐私**：所有记忆保存在本机 `data/` 目录，纯文本 + SQLite，随时可查看、编辑、归档或彻底删除，零数据上传。

---

## 三层记忆架构

```mermaid
flowchart LR
    Start["新对话开启<br/>SessionStart Hook / 首轮自动唤醒"] --> Core["第一层：核心皮层<br/>data/core_memory.md<br/>(800~1200 字明文)"]
    Start --> Working["第二层：海马体动态池<br/>data/memory.db (working)<br/>按艾宾浩斯保留分取 Top-K"]
    Chat["对话中按需回忆 / 写入<br/>标准 MCP: our-live-memory"] --> Working
    Chat <-->|"ONNX 语义 + jieba BM25<br/>混合检索 & 赫布强化"| Archive["第三层：冷档案库<br/>data/memory.db (archive)<br/>(平时 0 上下文占用)"]
    Sleep["睡眠重放整理<br/>sleep-consolidate"] -->|"保留分 < 0.25 自动归档"| Archive
    Sleep -->|"高重要度/高频回忆蒸馏覆写"| Core
```

### 核心数学模型

- **抗遗忘稳定度**（融合杏仁核重要度 $I \in [1, 5]$ 与赫布回忆次数 $n$）：
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n))$$
- **实时保留分**（距上次访问 $t$ 天）：
  $$R(t) = e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5}\right)$$
- **混合检索综合分**（中文余弦底噪截断 `[0.45, 0.78] -> [0, 1]` + jieba Okapi BM25）：
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$

---

## 开发者手动安装（命令行版）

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

## 内置 MCP 工具（`our-live-memory`）

| 工具名 | 说明 |
| :--- | :--- |
| `remember` | 写入新记忆到海马体，自动生成本地 ONNX 向量并执行高相似度（≥ 0.90）去重合并 |
| `recall_memory` | 本地 ONNX 语义 + jieba BM25 混合回忆（含冷库），命中后自动赫布强化 |
| `list_memories` | 透明列出当前海马体 / 冷库记录及其实时保留分 |
| `update_memory` | 覆写更新已有记忆并重新计算向量 |
| `forget_memory` | 默认归档至冷库，`hard_delete=True` 时彻底删除 |
| `read_core_memory` | 读取长期核心皮层 `core_memory.md` 全文 |
| `update_core_memory` | 覆写精简后的长期核心记忆（内置 1200 字软上限提示） |
| `sleep_consolidate` | 睡眠重放分析/执行：低于阈值自动沉入冷库，筛出待晋升核心记忆候选 |
| `memory_stats` | 查看记忆库统计信息（字数、活跃条数、冷库条数、分类） |

配套技能：**`sleep-consolidate`** — 对 AI 说「做一次睡眠重放，整理一下记忆」，即可按标准流程完成衰减归档与核心记忆覆写蒸馏。

---

## 仓库目录结构

```text
our-live/
├── plugin.json                    # Antigravity 插件清单
├── hooks.json                     # SessionStart 生命周期钩子配置
├── mcp_config.example.json        # MCP 配置模板（install.py 会生成本机 mcp_config.json）
├── install.py                     # 跨平台一键安装与模型下载脚本
├── requirements.txt               # 精简 Python 依赖（仅 5 个包）
├── data/
│   └── core_memory.example.md     # 长期核心记忆模板（个人真实数据已在 .gitignore 中排除）
├── rules/
│   └── AGENTS.md                  # 防刻板印象与场景隔离相处准则
├── skills/
│   └── sleep-consolidate/
│       └── SKILL.md               # 睡眠重放整理技能
├── server/
│   ├── config.py                  # 路径与算法超参配置
│   ├── decay.py                   # 纯标准库艾宾浩斯遗忘 + 赫布强化计算
│   ├── embedder.py                # 离线 INT8 ONNX 中文向量推理引擎
│   ├── scoring.py                 # ONNX 语义 + jieba BM25 混合打分
│   ├── store.py                   # SQLite (WAL) 存储与 core_memory.md 读写
│   ├── session_hook.py            # 纯标准库毫秒级 SessionStart 唤醒脚本
│   └── memory_mcp.py              # 常驻标准 stdio MCP Server（全平台通用）
└── tests/
    └── verify_our_live.py         # 端到端功能、性能与防误触发验证脚本
```

---

## 隐私与安全说明

- `.gitignore` 已默认屏蔽 `data/core_memory.md`、`data/memory.db*`、`data/bge-small-zh-v1.5/`、`mcp_config.json` 与 `.venv/`。
- 如果你 Fork 本仓库或基于本仓库二次开发，**切勿将自己的 `data/core_memory.md` 或 `data/memory.db` 提交到公开仓库**。

## License

本项目采用 [MIT License](LICENSE) 开源，欢迎自由使用、修改与提交 PR。
