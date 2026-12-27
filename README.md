# Our Live · 本地类人脑长期记忆系统（v1.1.0 · 全平台 MCP 通用）

**简体中文** | [English](README_EN.md) | [完整更新日志 (Changelog)](CHANGELOG.md)

> **Local, brain-inspired persistent memory for AI agents** — combining an Ebbinghaus forgetting curve, `1.6×` emotional anchor weighting, offline INT8 ONNX semantic + BM25 hybrid retrieval, and zero-cron high-watermark auto-sleep.
>
> 原生为 **[Antigravity](https://antigravity.google/)** 打造，同时底层基于标准 **MCP (stdio)** 协议，可无缝接入 **DeepSeek（Harness / Cline / Cherry Studio 等本地 Agent）**、**ChatGPT / OpenAI Codex**、**Claude Desktop / Claude Code**、**Cursor**、**Windsurf** 等所有支持 MCP 的 AI 平台。

---

## 📑 目录（点击直达）

- [🆕 本版更新亮点（`v1.1.0` 相比 `v1.0.0` 强在哪？）](#whats-new)
- [🏆 为什么选择 Our Live？（核心优势一览）](#advantages)
- [🪄 傻瓜版教程：让你的 AI 帮你一键装 / 升级](#beginner-guide)
- [🌐 多平台适配指南（全平台 MCP & 共享大脑）](#multi-platform)
- [✨ 三层类人脑架构与数学模型](#architecture)
- [💻 开发者手动安装（命令行版）](#manual-install)
- [🧰 内置 9 大 MCP 工具与睡眠重放技能](#mcp-tools)
- [🎨 个性化定制与参数调优（进阶扩展）](#customization)
- [📁 仓库目录结构与隐私安全说明](#structure-privacy)

---

<a id="whats-new"></a>
## 🆕 本版更新亮点（`v1.1.0` 相比 `v1.0.0` 强在哪？）

> 面向老用户快速了解升级收益；历代版本完整变更记录请查看独立页面 👉 **[CHANGELOG.md](CHANGELOG.md)**。

| 维度 | `v1.0.0`（上一版） | `v1.1.0`（本版升级） | 带来的实际好处 |
| :--- | :--- | :--- | :--- |
| **情感与闲聊权重** | 闲聊与工具记录同等衰减，容易只记“干了什么活” | **新增「情感锚点（`anchor`）」享 `1.6×` 抗遗忘加成** + 规则明确“重情感共鸣，轻琐碎杂活” | 真诚的思想碰撞、温暖共识不再被日常杂活挤掉，同时严守防刻板印象原则 |
| **睡眠整理触发** | 需要手动提醒；外部定时任务离线易堆积且难移植 | **零定时任务 · 纯高水位智能触发**（新增 ≥6 / 待晋升 ≥3 / 海马体 ≥12）+ **过期琐事零消耗自动归档** | 爱聊当天就能及时整理、不被死板天数卡住；离线再久回来也 0 空跑、0 堆积、全平台免配置 |
| **核心皮层容量** | 软上限固定 `1200` 字，内容一多就弹超限提示 | **软上限放宽至 `2500` 字**，且支持环境变量 `OUR_LIVE_CORE_SOFT_LIMIT` 自由开关 | 核心画像更从容丰满，同时避免注意力稀释与 Token 浪费（`memory.db` 依然永久无上限） |
| **跨平台睡眠感知** | 仅依赖手动或 Antigravity 钩子 | `SessionStart`、`remember`、`read_core_memory`、`memory_stats` 均透传 `sleep_status` | DeepSeek Harness、Codex、Claude、Cursor 同样天生具备高水位自动睡眠感知 |
| **老版本升级成本** | — | **100% 无损自动迁移旧库** | 直接拉取最新代码覆盖更新，自动新增状态表与字段，既有个人记忆零丢失 |

---

<a id="advantages"></a>
## 🏆 为什么选择 Our Live？（核心优势一览）

相比市面上常见的“云端记忆插件”或“直接堆文本的简易记忆”，`our-live` 专门解决了 6 个真实痛点：

1. **🧠 真正会“遗忘”与“重感情”的类人脑设计**：不是把所有废话死塞进上下文——内置改良艾宾浩斯遗忘 + 赫布回忆强化 + **情感锚点 `1.6×` 抗遗忘加成**，琐事自然沉底、重要共识越聊越牢。
2. **⚡ 100% 本地离线 + 毫秒级响应**：`SessionStart` 钩子纯标准库 `< 60 ms` 热启动；23 MB INT8 量化 ONNX 模型纯 CPU 推理仅 **~1.5 ms**，搭配 `jieba` BM25 与中文余弦底噪截断，不提原词也能精准联想，且绝不误触发串台。
3. **🌙 零定时任务、零空跑的高水位睡眠**：AI 只在被触发时“苏醒”，因此抛弃了死板的 Cron 定时任务——过期琐事纯本地 0 额度静默归档，深度蒸馏严格按清醒交互产生的记忆水位触发，离线三个月回来也绝不空烧额度或堆积任务。
4. **🛡️ 有温度更有边界（防刻板印象 + 场景隔离）**：内置双铁律——**“记忆是用来接住对方的，不是用来框住对方的”**，永远以当下真实表达为准；查报错/写代码时干脆高效绝不强行玩梗，日常闲聊时自然接住默契。
5. **🌐 跨平台通用 & 多 AI 共享一颗大脑**：标准 MCP (stdio) 架构，一次装好即可接入 Antigravity、DeepSeek 本地 Harness、Codex、Claude Code、Cursor、Cherry Studio；指向同一个本地 `data/` 目录即可让多个 AI 共享记忆。
6. **🔒 彻底透明的本地隐私 + 零代码傻瓜上手**：纯文本 Markdown + SQLite 全存在你本机，随时可看可改可删、零数据上传；不懂命令行也能直接复制一段提示词让 AI 自己给自己装完！

---

<a id="beginner-guide"></a>
## 🪄 傻瓜版教程：不会写代码？直接让你的 AI 帮你装！

你**不需要懂 Git、Python 或命令行**——只要把下面对应的提示词直接复制发给你的 AI 智能体，它就会全程帮你下好、装好、配好、测好！

### 场景 1：新用户 · Antigravity 一键安装（原生长出全部功能）

> 请帮我把 GitHub 上的本地记忆插件 `https://github.com/linzhong-ai/our-live` 安装到我的电脑上：
> 1. 克隆到我电脑里，运行 `python install.py --mirror modelscope`（如果国内镜像失败就自动换默认源）把它部署到 Antigravity 全局插件目录；
> 2. 装完后运行自检测试确认通过，不要覆盖我已有的个人记忆；
> 3. 全程遇到需要我点确认弹窗的地方提醒我一声，装完告诉我怎么启用和验证。

### 场景 2：新用户 · 其他 AI 平台（DeepSeek 本地 Harness / Codex / Claude Code / Cursor / Windsurf / Cline / Cherry Studio）

> 请帮我把 GitHub 上的开源项目 `https://github.com/linzhong-ai/our-live` 接入为你自己的本地长期记忆系统：
> 1. 先帮我把仓库克隆到本地一个固定目录（比如我的用户目录下的 `our-live`），然后执行 `python install.py --in-place --mirror modelscope` 完成虚拟环境、23 MB 离线中文模型下载与自检；
> 2. 脚本跑完后会输出一段标准 `mcpServers` 配置，请帮我把 `our-live-memory` 这个 MCP 服务配置到你当前所在的平台里；
> 3. 请读取仓库里的 `rules/AGENTS.md` 作为我们的记忆相处准则；如果当前平台不支持自动启动钩子，请你在规则里加上一条：“每次新对话开始时，先静默调用 `read_core_memory()` 和 `list_memories(layer='working', limit=6)` 唤醒我的长期和近期记忆，并留意返回的 `sleep_status`”；
> 4. 全部配完后调用一次 `memory_stats` 帮我验收，并用人话告诉我结果。

### 场景 3：老用户 · 从 `v1.0.0` 无损升级到 `v1.1.0`

> 请帮我把本地已安装的 `our-live` 拉取最新 `https://github.com/linzhong-ai/our-live` 代码升级到 `v1.1.0`：先备份我的 `data/core_memory.md` 和 `data/memory.db`，再用 `python install.py`（或 `--in-place`）覆盖更新代码并跑通 `tests/verify_our_live.py`，最后确认我原来的记忆完整无损。

### 💡 小白跟 AI 沟通的 3 条防踩坑口诀
1. **卡在下载模型 / 网速慢**：直接跟 AI 说 *“下载太慢了，帮我切换 `--mirror modelscope`（或换成 HuggingFace 源）重新下”*。
2. **看不懂报错**：直接把红字报错整段复制发给 AI，说 *“报了这个错，帮我修一下再重试”*。
3. **验收是否真的装好了**：重启软件开一个**全新对话**，问一句 *“帮我查一下 `our-live` 的 `memory_stats`，顺便记住我喜欢喝美式咖啡”*，再开一个新对话问 *“我平时喜欢喝什么？”*，答对了就大功告成！

---

<a id="multi-platform"></a>
## 🌐 多平台适配说明（Antigravity / DeepSeek / ChatGPT / Claude / Cursor 等）

`our-live` 由三部分解耦组成：**① MCP 记忆引擎（`server/memory_mcp.py`）**、**② 相处准则（`rules/AGENTS.md`）**、**③ 开场唤醒钩子（`server/session_hook.py`）**，不同平台按能力无缝适配：

| 平台 / 客户端 | 接入方式 | 支持程度 | 说明 |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python install.py` 一键装入全局插件目录 | ⭐⭐⭐⭐⭐ 完整原生 | 自动启用 MCP + `<60ms` `SessionStart` 钩子 + `AGENTS.md` + 睡眠重放技能 |
| **Claude Code / Claude Desktop** | 注册 `server/memory_mcp.py` 为 MCP + 将 `rules/AGENTS.md` 放入 `CLAUDE.md` / 项目指令 | ⭐⭐⭐⭐⭐ 完整体验 | 首轮调 `read_core_memory()` 同样自动完成零消耗归档与高水位睡眠检测 |
| **DeepSeek + 本地 Agent / Harness**（DeepSeek Harness、Cline、Roo Code、Cherry Studio、OpenClaw 等） | 在客户端 MCP 设置中填入标准 stdio 配置 + 将 `rules/AGENTS.md` 加入系统提示词/规则 | ⭐⭐⭐⭐⭐ 完整体验 | 本地运行、零数据上传；支持 Hooks 的 Harness 可直接挂 `session_hook.py` |
| **OpenAI Codex CLI / 支持本地 MCP 的 ChatGPT 客户端** | 在 `~/.codex/config.toml` 或客户端 MCP 设置中挂载 `server/memory_mcp.py` + `AGENTS.md` | ⭐⭐⭐⭐⭐ 完整体验 | 可与 Antigravity 指向同一个 `data/` 共享记忆库 |
| **Cursor / Windsurf** | MCP Settings 填入 `mcp_config.json` + Rules 引入 `rules/AGENTS.md` | ⭐⭐⭐⭐⭐ 完整体验 | 写代码严格遵守“场景隔离原则”，不乱串台 |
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

> **跨平台“一句话”复刻开场自动回忆 + 高水位自动睡眠**：
> 如果你用的平台没有 `SessionStart` 钩子，只需把下面这句话连同 `rules/AGENTS.md` 一起放入平台规则 / System Prompt：
>
> `每次新对话首轮，请先静默调用 read_core_memory() 与 list_memories(layer="working", limit=6) 唤醒长期与近期记忆；若返回的 sleep_status.sleep_due 为 true，请在闲聊或任务自然收尾时提议并执行一次睡眠重放。`

---

<a id="architecture"></a>
## ✨ 三层类人脑架构与数学模型

```mermaid
flowchart LR
    Start["新对话开启<br/>SessionStart Hook / read_core_memory<br/>(<60ms + 零消耗自动归档)"] --> Core["第一层：核心皮层<br/>data/core_memory.md<br/>(软上限 2500 字明文)"]
    Start --> Working["第二层：海马体动态池<br/>data/memory.db (working)<br/>无容量上限 · 按保留分取 Top-6"]
    Chat["对话中按需回忆 / 写入<br/>标准 MCP: our-live-memory"] --> Working
    Chat <-->|"ONNX 语义 + jieba BM25<br/>混合检索 & 赫布强化"| Archive["第三层：冷档案库<br/>data/memory.db (archive)<br/>(平时 0 上下文占用)"]
    Pressure["纯高水位睡眠压力<br/>写入≥6 / 候选≥3 / 活跃≥12<br/>(零定时任务 · 无时间锁)"] --> Sleep["睡眠重放整理<br/>sleep-consolidate"]
    Sleep -->|"保留分 < 0.25 归档"| Archive
    Sleep -->|"蒸馏覆写 + 重置水位"| Core
```

### 核心数学模型

- **抗遗忘稳定度**（融合重要度 $I \in [1, 5]$、赫布回忆次数 $n$ 与情感锚点倍率 $\gamma_{\text{anchor}} = 1.6$）：
  $$S = S_0 \cdot (1 + 0.8 I) \cdot (1 + 0.5 \ln(1 + n)) \cdot \gamma$$
  *(普通记忆 $\gamma = 1.0$，情感锚点 `category="anchor"` $\gamma = 1.6$。)*
- **实时保留分**（距上次访问 $t$ 天，情感锚点额外附加柔和鲜活加权 $+0.08 \cdot e^{-t/S}$）：
  $$R(t) = \min\!\left(1.0,\; e^{-t / S} \cdot \left(0.4 + 0.6 \cdot \frac{I}{5} + b_{\text{anchor}}\right)\right)$$
- **混合检索综合分**（中文余弦底噪截断 `[0.45, 0.78] -> [0, 1]` + jieba Okapi BM25）：
  $$\text{final} = \text{relevance} \cdot (0.55 + 0.45 \cdot R(t))$$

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
## 🧰 内置 9 大 MCP 工具与睡眠重放技能

| 工具名 | 说明 |
| :--- | :--- |
| `remember` | 写入新记忆到海马体（支持 `category="anchor"` 情感锚点加成），自动向量去重合并（≥ 0.90）并返回 `sleep_status` |
| `recall_memory` | 本地 ONNX 语义 + jieba BM25 混合回忆（含冷库），命中自动赫布强化（冷库满 2 次自动复活回海马体） |
| `list_memories` | 透明列出海马体 / 冷库记录、实时保留分与是否已审阅状态 |
| `update_memory` | 覆写更新已有记忆、刷新向量并重置审阅标记 |
| `forget_memory` | 默认归档至冷库，`hard_delete=True` 时彻底删除 |
| `read_core_memory` | 读取长期核心皮层 `core_memory.md`，同步触发零消耗过期归档并返回 `sleep_status` |
| `update_core_memory` | 覆写精简后的长期核心记忆（2500 字软上限提示，绝不截断） |
| `sleep_consolidate` | 睡眠重放分析/执行：`apply=True` 时归档低分琐事并重置高水位计数器与审阅时间戳 |
| `memory_stats` | 查看记忆库整体统计信息、软上限状态与实时高水位睡眠压力 |

配套技能：**`sleep-consolidate`** — 对 AI 说「做一次睡眠重放，整理一下记忆」（或在 `sleep_due=true` 时顺手执行），即可按标准流程完成衰减归档、核心记忆覆写蒸馏与水位重置。

---

<a id="customization"></a>
## 🎨 个性化定制与参数调优（进阶扩展）

`our-live` 的全部记忆曲线参数、高水位阈值、相处性格与存储路径都高度解耦，你可以按自己的习惯自由调教：

### 1. 免改代码的环境变量配置（直接在 `mcp_config.json` 的 `env` 中配置即可）

| 环境变量 | 默认值 | 作用与个性化玩法 |
| :--- | :---: | :--- |
| `OUR_LIVE_DATA_DIR` | `<插件目录>/data` | 指定记忆数据目录。**多 AI 共享大脑：在 Antigravity、Codex、Claude、DeepSeek Harness 中指向同一个本地文件夹即可共享记忆（SQLite WAL 安全并发）！** |
| `OUR_LIVE_CORE_SOFT_LIMIT` | `2500` | 核心皮层 `core_memory.md` 软上限提醒字数（**不截断**；设为 `0` 可彻底关闭超限提示） |
| `OUR_LIVE_ANCHOR_MULT` | `1.6` | 情感锚点（`anchor`）抗遗忘半衰期倍率（想更长情可调到 `2.0`） |
| `OUR_LIVE_SLEEP_WRITES` | `6` | 自上次睡眠后累计新写入多少条触发高水位睡眠提醒 |
| `OUR_LIVE_SLEEP_PROMOTE` | `3` | 累计多少条尚未审阅的高价值/情感锚点记忆触发睡眠提醒 |
| `OUR_LIVE_SLEEP_HIGH_WATERMARK` | `12` | 海马体活跃条数达到多少（且有新增）触发高水位提醒 |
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

### 3. 定制 AI 的相处性格与核心档案

- **微调相处准则**：直接编辑 `rules/AGENTS.md`，可自由调整说话温度、场景隔离严格度、情感锚点记录偏好或写入确认策略。
- **直接编辑核心画像**：用任意编辑器打开 `data/core_memory.md`，你写下的每一句都会在下一次对话 `< 60 ms` 内生效。

---

<a id="structure-privacy"></a>
## 📁 仓库目录结构与隐私安全说明

```text
our-live/
├── plugin.json                    # Antigravity 插件清单（v1.1.0）
├── hooks.json                     # SessionStart 生命周期钩子配置
├── mcp_config.example.json        # MCP 配置模板（install.py 会生成本机 mcp_config.json）
├── install.py                     # 跨平台一键安装与模型下载脚本
├── requirements.txt               # 精简 Python 依赖（仅 5 个包）
├── CHANGELOG.md                   # 完整版本更新日志
├── data/
│   └── core_memory.example.md     # 长期核心记忆模板（个人真实数据已在 .gitignore 中排除）
├── rules/
│   └── AGENTS.md                  # 防刻板印象、场景隔离与情感锚点相处准则
├── skills/
│   └── sleep-consolidate/
│       └── SKILL.md               # 睡眠重放整理技能
├── server/
│   ├── config.py                  # 路径、算法超参与高水位环境变量配置
│   ├── decay.py                   # 纯标准库艾宾浩斯遗忘 + 赫布强化 + 情感锚点加成
│   ├── embedder.py                # 离线 INT8 ONNX 中文向量推理引擎
│   ├── scoring.py                 # ONNX 语义 + jieba BM25 混合打分
│   ├── store.py                   # SQLite (WAL) 存储、零消耗归档与高水位睡眠状态机
│   ├── session_hook.py            # 纯标准库毫秒级 SessionStart 唤醒脚本
│   └── memory_mcp.py              # 常驻标准 stdio MCP Server（全平台通用）
└── tests/
    └── verify_our_live.py         # 端到端性能、召回、高水位睡眠与情感锚点验证脚本
```

### 隐私与安全说明
- `.gitignore` 已默认屏蔽 `data/core_memory.md`、`data/memory.db*`、`data/bge-small-zh-v1.5/`、`mcp_config.json` 与 `.venv/`。
- 如果你 Fork 本仓库或基于本仓库二次开发，**切勿将自己的 `data/core_memory.md` 或 `data/memory.db` 提交到公开仓库**。

### License
本项目采用 [MIT License](LICENSE) 开源，欢迎自由使用、修改与提交 PR。
