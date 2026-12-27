# 更新日志（Changelog）

本文件记录 `our-live` 每个版本**相对前一版本的新增能力、优化与变更**，方便访客清晰追踪项目演进。

---

## [v1.0.0] - 2026-12-26（首个开源发布版）

### 新增功能
- **三层类人脑本地记忆架构**：核心皮层（`data/core_memory.md`）+ 海马体动态池（`memory.db · working`）+ 冷档案库（`memory.db · archive`）。
- **纯标准库毫秒级启动钩子**：`server/session_hook.py` 仅依赖 Python 标准库，新对话 `< 60 ms` 自动注入核心记忆与 Top-6 鲜活近况。
- **改良艾宾浩斯遗忘 + 赫布回忆强化**：重要度（1～5）与回忆次数共同拉长记忆半衰期，冷库记忆被反复唤起满 2 次自动复活回海马体。
- **纯离线中文语义 + BM25 混合检索**：基于 `onnxruntime` 运行 23 MB INT8 量化 `bge-small-zh-v1.5`（CPU 热推理 ~1.5 ms）+ `jieba` Okapi BM25 + 余弦底噪截断防串台。
- **9 个标准 MCP 工具与睡眠重放技能**：完整覆盖写入查重、混合回忆、透明查看、覆写更新、归档删除、核心皮层读写与睡眠重放（`sleep-consolidate`）。
- **两条核心记忆相处准则**：`rules/AGENTS.md` 内置「防刻板印象最高铁律」与「场景隔离原则」。
- **跨平台一键安装与全平台文档**：提供 `install.py`（支持 HuggingFace / ModelScope 自动切换）、中英双语 README、零代码 AI 代装提示词及多平台 MCP 接入指南。
