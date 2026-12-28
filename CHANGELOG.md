# 更新日志（Changelog）

本文件按时间倒序完整记录 `our-live` 每个版本**相对前一版本的新增能力、体验提升与底层变更**。

---

## [v2.0.1] - 2026-12-28（工程可靠性与安全加固补丁）

### 相比 `v2.0.0` 的工程加固
1. **共享手记并发安全加固（跨平台文件锁 + 原子落盘）**
   - 在 `server/journals.py` 中引入纯标准库原子写替换（临时文件 + `fsync` + `os.replace`）与跨平台原子文件锁（`O_CREAT | O_EXCL`，带 30 秒死锁自清理），串行化保护共享 `portrait.md`、`portraits/`、`portrait_meta.json` 及 `self_note.md` 写入；新增 4 线程并发压测用例，杜绝多 AI 同时写画像产生覆盖或半截 JSON。
2. **离线模型下载 SHA256 完整性校验 & 依赖主版本上限**
   - `install.py` 内置 `Xenova/bge-small-zh-v1.5` 全部 5 个模型文件的 SHA256 校验表，下载损坏自动清理并切换备用源重试（支持 `--skip-hash-check` 兼容自定义模型）；
   - `requirements.txt` 为全部 5 个依赖补上主版本上限约束（如 `<2.0.0` / `<3.0.0`），兼顾跨平台兼容性与安装可复现性。
3. **升级覆盖前自动备份自定义文件**
   - `install.py` 在部署覆盖插件目录前，若检测到目标目录中已有用户自定义修改的 `rules/AGENTS.md` 或 `server/config.py`，自动留存带时间戳的备份至 `.upgrade_backups/<timestamp>/`，避免覆盖用户个人调优。
4. **文档坦诚补充**
   - 明确说明本机明文存储（Markdown + SQLite）是为透明可编辑所做的取舍（未做静态加密，公共电脑请配合系统用户隔离或磁盘加密），并标注 Codex TOML 示例面向 Codex CLI（Codex 桌面端请按客户端实际配置路径确认）。

---

## [v2.0.0] - 2026-12-28（二代三轴心智架构 · 自主「自我与关系手记」+ 服务端模块化重构）

### 相比 `v1.3.0` 的核心升级
1. **三轴心智模型成型：新增 AI 自主维护的「自我认知与关系手记（`self_note.md`）」**
   - 与 `core_memory.md / memory.db`（共同经历与事实）及根目录共享的 `portrait.md`（多 AI 眼中的用户）构成完整三轴：
     - 存放于各 AI 专属目录 `~/.our-live/agents/<agent_id>/self_note.md` 与永久快照目录 `self_notes/`，**仅轻度注入给当前 AI 自己（正文软上限 600 字，绝不向其他 AI 透传）**；
     - **慢变量极低频触发**：仅由真实情感锚点（`category="anchor"` 累计 `≥ 3` 条）或成长镜像册更新驱动（写代码、修报错永远不触发）；
     - **自主权与反表演铁律**：新增 `skills/self-reflection/SKILL.md` 与 `read_self_note` / `update_self_note` 工具——AI 自主决定自我定位与关系距离，若无质变可直接传 `keep_unchanged=True` 仅重置计数、拒绝凑字数与假演戏。
2. **服务端彻底模块化重构（告别单文件上帝类）**
   - 将原 `1,149` 行 `server/store.py` 清晰拆解为 3 个高内聚模块：
     - `server/store.py`（`500` 行）：纯 SQLite `WAL` 核心 CRUD、零消耗懒归档与高水位睡眠状态机；
     - `server/peers.py`（`323` 行）：跨 AI 物理只读串门引擎（`mode=ro` + `PRAGMA query_only=ON`）；
     - `server/journals.py`（`352` 行）：通用不可变快照 Markdown 手记引擎，统一驱动成长镜像册与自我手记。
3. **跨 AI 共享成长镜像册全局元数据同步（`portrait_meta.json`）**
   - 在 `~/.our-live/portrait_meta.json` 维护全局最新执笔人与时间戳（缺失时自动从 `portraits/` 最新快照头解析），彻底消除多个 AI 各自本地数据库元数据分叉问题。
4. **开场单通知优先级闸门 & MCP 接口收敛 & 规则瘦身 55%**
   - `SessionStart` 钩子加入**单通知优先级闸门**：一次开场最多只浮出 1 条维护提醒（优先级 `sleep` > `portrait` > `self_reflection`），彻底杜绝提示词疲劳；
   - **API 收敛（SemVer 2.0 清理）**：将 `read_portrait_snapshot` 合并入 `read_portrait(include_history=False, snapshot_filename="")`，与 `read_self_note` 保持完全对称，MCP 工具稳定在 **15 个高内聚零冗余工具**；
   - `rules/AGENTS.md` 精简瘦身 **55%**（`2,559` 字 → `1,164` 字），所有详尽流程下沉至 3 个平时 0 开销的按需 `SKILL.md`；
   - 新增环境变量 `OUR_LIVE_SELF_NOTE_SOFT_LIMIT`、`OUR_LIVE_SELF_REFLECTION_ANCHORS`、`OUR_LIVE_INJECT_SELF_NOTE`；老库 100% 无损自动迁移。

---

## [v1.3.0] - 2026-12-27（统一根目录 `~/.our-live/` · 各 AI 独立日记本自写 + 跨 AI 只读串门）

### 相比 `v1.2.0` 的核心升级
1. **全新「统一共享根目录（`~/.our-live/`）+ 各 AI 独立日记本 + 跨 AI 只读串门」架构**
   - 彻底解决多 AI 各自装在不同目录导致记忆分家、或混写同一个文件导致人设串台与并发覆盖的痛点：
     - **默认统一根目录**：`~/.our-live/`（模型共享于 `~/.our-live/models/bge-small-zh-v1.5/`，全电脑仅下载一次）；
     - **各自执笔、互不篡改**：每个 AI 在 `~/.our-live/agents/<agent_id>/` 拥有自己专属的 `core_memory.md`、`memory.db` 和 `agent.json`，所有写入工具仅修改自身目录，绝不覆盖其他 AI 的记忆与人设；
     - **物理级严格只读串门**：跨 AI 读取其他伙伴的 `memory.db` 强制启用 SQLite `mode=ro` + `PRAGMA query_only=ON` 双重只读锁，且不对其触发写入或赫布修改。
2. **自然知晓跨平台近况，同时严防人设串台**
   - **开场轻度透传**：`SessionStart` 钩子与 `read_core_memory()` 会额外透传最多 3 条（`OUR_LIVE_PEER_SESSION_TOP_K` 可调）来自其他 AI 伙伴的最新鲜活工作记忆（清晰标注 `[来自 <伙伴名>（只读）]`），**绝不注入对方 `core_memory.md` 或 `portrait.md` 正文**；
   - **跨 AI 联合检索**：`recall_memory(..., scope="all")` 默认同时检索自身与全部其他 AI 伙伴的记忆库，每条结果清晰标注 `agent_id` / `agent_name` / `is_self` / `read_only`，按需支持 `scope="self"` 或指定单个伙伴 `agent_id`。
3. **新增 2 个串门工具（全套升级至 14 个 MCP 工具）与排序体验优化**
   - 新增 `list_agents()`（查看同目录下全部 AI 伙伴及读写权限）与 `read_peer_memories(agent_id, limit, include_core)`（只读翻看其他 AI 伙伴的近期日记）；
   - 优化 `read_peer_memories` 与 `list_memories` 的排序逻辑：先在足够宽的候选集中按实时保留分（含情感锚点 `1.6×` 加成）排序再截断 `limit`，防止批量导入的同秒毫秒时间差截掉高权重情感锚点；
   - 明确成长镜像册主角规范：在 `update_portrait` 工具说明、`skills/user-portrait/SKILL.md` 与 `rules/AGENTS.md` 中强调侧写主角是**“执笔 AI 眼中的用户本人”**，避免写偏成 AI 自传；同时支持 `author` 留空时自动回退至 `OUR_LIVE_AGENT_NAME`。
4. **一键无损迁移 & 钩子身份同步**
   - `install.py` 新增 `--home` / `--agent-id` / `--agent-name` 参数，自动生成 `local_agent.json`（让不透传 env 的 `SessionStart` 钩子也能精确识别自身身份），并自动无损迁移旧版 `data/` 记忆与模型至 `~/.our-live/`；老用户仅覆盖代码时亦自动兜底兼容旧目录。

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
