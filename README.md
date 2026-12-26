# Our Live · 本地类人脑长期记忆插件

> **Local, brain-inspired persistent memory plugin for [Antigravity](https://antigravity.google/)** — combining an Ebbinghaus forgetting curve, Hebbian recall reinforcement, offline INT8 ONNX Chinese semantic + BM25 hybrid retrieval, and sleep consolidation.

`our-live` 是一套 **100% 本地离线、完全透明可控** 的三层类人脑长期记忆插件。它原生为 Antigravity 打包，同时核心记忆后端 `server/memory_mcp.py` 遵循标准 **MCP (stdio)** 协议，也可独立接入其他支持 MCP 的 AI 客户端。它把确定性的记忆衰减数学建模、本地语义检索与大模型理解结合在一起，让 AI 在跨对话协作中既能自然接住你的长期脉络，又保持清晰边界、绝不贴死标签。

---

## 核心特性

- **三层类人脑架构**：长期核心皮层（明文 Markdown）+ 海马体动态池（SQLite）+ 冷档案库（零常驻上下文占用）。
- **毫秒级启动零卡顿**：`SessionStart` 钩子仅依赖 Python 标准库，新对话开启时 `< 50 ms` 完成核心记忆与鲜活近况注入。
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
    Start["新对话开启<br/>SessionStart Hook (<50ms)"] --> Core["第一层：核心皮层<br/>data/core_memory.md<br/>(800~1200 字明文)"]
    Start --> Working["第二层：海马体动态池<br/>data/memory.db (working)<br/>按艾宾浩斯保留分取 Top-K"]
    Chat["对话中按需回忆 / 写入<br/>MCP: our-live-memory"] --> Working
    Chat <-->|"ONNX 语义 + jieba BM25<br/>混合检索 & 赫布强化"| Archive["第三层：冷档案库<br/>data/memory.db (archive)<br/>(平时 0 上下文占用)"]
    Sleep["睡眠重放技能<br/>sleep-consolidate"] -->|"保留分 < 0.25 自动归档"| Archive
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

## 快速安装

环境要求：**Python 3.10+**，已安装 Antigravity。

### 1. 克隆仓库

```bash
git clone https://github.com/linzhong-ai/our-live.git
cd our-live
```

### 2. 运行一键安装脚本

```bash
# 默认下载源（HuggingFace，失败自动切换 ModelScope）
python install.py

# 中国大陆用户推荐直接指定 ModelScope 镜像源下载约 23 MB 离线模型
python install.py --mirror modelscope
```

`install.py` 会自动完成：
1. 将插件部署到 `~/.gemini/config/plugins/our-live/`；
2. 创建独立虚拟环境 `.venv` 并安装 5 个轻量依赖（`mcp`, `onnxruntime`, `tokenizers`, `jieba`, `numpy`）；
3. 下载本地量化 ONNX 模型 `Xenova/bge-small-zh-v1.5`；
4. 生成适配你本机路径与操作系统的 `mcp_config.json` 与 `hooks.json`；
5. 从 `data/core_memory.example.md` 初始化你的个人 `data/core_memory.md`（若已存在则保留）；
6. 自动运行端到端验证测试 `tests/verify_our_live.py`。

### 3. 重启 Antigravity 生效

重启 Antigravity 后，在插件管理中确认 **Our Live** 已启用，即可直接开始使用！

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
├── requirements.txt               # 精简 Python 依赖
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
│   └── memory_mcp.py              # 常驻 stdio MCP Server
└── tests/
    └── verify_our_live.py         # 端到端功能、性能与防误触发验证脚本
```

---

## 隐私与安全说明

- `.gitignore` 已默认屏蔽 `data/core_memory.md`、`data/memory.db*`、`data/bge-small-zh-v1.5/`、`mcp_config.json` 与 `.venv/`。
- 如果你 Fork 本仓库或基于本仓库二次开发，**切勿将自己的 `data/core_memory.md` 或 `data/memory.db` 提交到公开仓库**。

## License

本项目采用 [MIT License](LICENSE) 开源，欢迎自由使用、修改与提交 PR。
