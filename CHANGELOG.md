# 更新日志（Changelog）

本文件按时间倒序完整记录 `our-live` 每个版本**相对前一版本的新增能力、体验提升与底层变更**。

---

## [v1.2.0] - 2026-12-27（多 AI 共写「成长镜像册」& 防单次打爆级联触发）

### 相比 `v1.1.0` 的核心升级
1. **新增多 AI 署名共写「成长镜像册（User Portrait）」**
   - 新增独立动态侧写文件 `data/portrait.md` 与永久不可变历史快照目录 `data/portraits/YYYY-MM-DD_HHMM_<AI署名>.md`；
   - 配套新增技能 `skills/user-portrait/SKILL.md` 与 `rules/AGENTS.md` 第 4 条准则：严格执行**反巴纳姆效应**（每句判断必须有真实共同经历/情感锚点支撑，拒绝星座套话与廉价彩虹屁），并**强制如实署名**（如 `"Gemini (Antigravity)"`、`"DeepSeek Harness"`、`"Claude Code"`、`"Codex"`）；
   - 当一台电脑上的多个 AI 共享同一份 `OUR_LIVE_DATA_DIR` 时，不同模型可以接力续写并互相呼应各自视角下的新发现，历代快照永久留存不覆盖，形成跨时间、跨模型的个人成长档案。
2. **防单次大改打爆 · 深层记忆级联触发机制（零定时任务 · 无日历锁）**
   - 借鉴「海马体满水位 → 睡眠蒸馏」的级联思想，画像更新由深层核心记忆的累计演进自动驱动：
     - 每次调用 `update_core_memory` 时自动用 `difflib.SequenceMatcher` 计算实质变化率：低于 `8%` 的错别字/标点微调不计数；达到 `≥ 8%` 的实质更新**单次最多只计 `+1` 轮**，彻底杜绝“单次重写字数多就连续触发画像”；
     - 满足 **条件 A**（累计经历 `≥ 3` 轮有效深层记忆更新）或 **条件 B**（新沉淀 `≥ 4` 条情感锚点且至少经历 `≥ 1` 轮深层更新）时，自动透传 `portrait_status.portrait_due = true`；
     - 执笔更新后自动清零计数器，绝不死循环重复提醒。
3. **零开场上下文污染**
   - `SessionStart` 启动钩子**绝不注入 `portrait.md` 正文**（平时 0 Token 额外开销、绝不干扰写代码/查报错），仅在 `portrait_due = true` 时附加一条轻量提示，且严格遵循场景隔离原则（正事不打断、闲聊或自然收尾再续写）。
4. **新增 3 个 MCP 工具（全套升级至 12 个）与 3 个免改代码环境变量**
   - 新增 `read_portrait`（读取当前侧写与历代署名快照目录）、`update_portrait`（强制署名落盘并永久归档快照）、`read_portrait_snapshot`（带路径穿越校验的安全历史快照读取）；
   - 新增可调环境变量 `OUR_LIVE_PORTRAIT_CORE_UPDATES`（默认 `3`）、`OUR_LIVE_PORTRAIT_ANCHORS`（默认 `4`）、`OUR_LIVE_PORTRAIT_MIN_CHANGE_RATIO`（默认 `0.08`）；
   - 新增模板 `data/portrait.example.md`，并在 `.gitignore` 中默认屏蔽 `data/portrait.md` 与 `data/portraits/`；`v1.0.0` / `v1.1.0` 老库 100% 无损自动迁移。

---

## [v1.1.0] - 2026-12-27（智能高水位睡眠 & 情感锚点升级）

### 相比 `v1.0.0` 的核心升级
1. **新增「情感锚点（`category="anchor"`）」高权重抗遗忘机制**
   - 在 `server/decay.py`、`config.py`、`scoring.py`、`store.py`、`session_hook.py` 与 `memory_mcp.py` 中引入情感锚点加成：日常闲聊中的真诚触动、人生与哲学思考、核心共识与共同默契享有 **`1.6×` 抗遗忘半衰期加成**（`OUR_LIVE_ANCHOR_MULT` 可调）与柔和鲜活排序加权（`+0.08`）；
   - 升级 `rules/AGENTS.md` 写入策略为 **“重情感共鸣，轻琐碎杂活”**，避免海马体被工具杂活占满而漏掉真正珍贵的对话；依然严守防刻板印象铁律，绝不固化标签。
2. **零定时任务 · 纯高水位智能睡眠机制（彻底摆脱死板 Cron 与日历锁）**
   - **第一级（零消耗自动归档）**：新对话开启（`SessionStart`）或调用 `read_core_memory()` / `memory_stats()` 时，本地纯 Python 自动将保留分 `< 0.25` 的过期琐事静默移入冷库（**0 大模型调用、0 额度消耗**）；
   - **第二级（纯记忆压力高水位触发）**：彻底不依赖自然日历天数或系统定时任务——只要满足「新增写入 `≥ 6` 条」「未审阅高价值/情感锚点 `≥ 3` 条」「海马体活跃条数 `≥ 12` 且有新增」任一条件，立即返回 `sleep_status.sleep_due = true`：
     - 高强度聊天当天即可触发，不被“不满 7 天”卡死；
     - 离线几周回来 0 空跑、0 堆积、全平台零配置即用；
     - 执行 `sleep_consolidate(apply=True)` 后自动清零写入计数并标记 `reviewed_at`，绝不死循环重复触发。
3. **放宽核心皮层软上限至 `2500` 字 & 支持环境变量免改代码调节**
   - `CORE_MEMORY_SOFT_LIMIT_CHARS` 从 `1200` 放宽至 **`2500`**（不截断内容，仅作精炼提醒），新增 `OUR_LIVE_CORE_SOFT_LIMIT`（设为 `0` 可关闭提示）及 `OUR_LIVE_SLEEP_*` 系列环境变量；总记忆库 `memory.db` 依然永久无上限。
4. **旧库无损自动迁移**
   - `v1.0.0` 用户直接覆盖升级后，首次运行自动在 `memory.db` 中无损新增 `meta` 状态表与 `reviewed_at` 字段，既有记忆 100% 保留不丢失。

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
