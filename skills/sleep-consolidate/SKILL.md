---
name: sleep-consolidate
description: >-
  Run a brain-inspired "sleep replay" consolidation pass for the our-live memory
  plugin: prune decayed short-term trivia to the cold archive, distill repeated
  or high-importance experiences into core_memory.md, reset high-watermark sleep
  pressure, and overwrite outdated life/project states. Use when the user asks
  to organize, compress, review, or sleep-consolidate memories, or when
  sleep_status.sleep_due is true at a natural pause.
---

# Our Live · 睡眠重放整理流程（v1.1.0）

像大脑在深度睡眠时由海马体向皮层重放蒸馏一样，本技能用于定期（或在达到高水位记忆压力时）整理 `our-live` 记忆库，保证记忆既鲜活又轻盈。

## 执行步骤

1. **查看当前睡眠分析报告（先不落盘）**
   调用 MCP 工具 `sleep_consolidate(apply=False)`，获取：
   - 所有处于 `working`（海马体）层记忆的实时保留分；
   - 低于遗忘阈值（`retention < 0.25`）的**待归档（淡忘）条目**；
   - 尚未审阅的高重要度（`importance >= 4`）或高频回忆（`access_count >= 3`）的**待晋升条目**。
2. **读取当前长期核心记忆**
   调用 `read_core_memory()`，检查 `core_memory.md` 里是否存在：
   - 已经过时的阶段性状态（例如已结束的旧阶段）；
   - 可以与“待晋升条目”合并压缩的长期变化。
3. **执行衰减归档并重置水位**
   调用 `sleep_consolidate(apply=True)`，将低于遗忘阈值的短期琐事自动沉入 `archive` 冷库（不会物理删除，未来靠强语义线索仍可唤起），并自动重置高水位计数器与审阅时间戳。
4. **语义蒸馏与覆写更新**
   将值得留存的新变化精炼成清晰表达，**覆写**旧状态后调用 `update_core_memory(...)`：
   - 细节已永久保存在无容量上限的 `memory.db` 中，`core_memory.md` 聚焦当下画像与主题索引，建议保持在 **1500～2500 字以内**（软上限，不截断）；
   - 严守“防刻板印象”原则，删除已经不再贴合用户现状的旧标签。
5. **向用户透明汇报**
   用简洁清晰的几行总结告诉用户：本次归档了哪几条短期记忆、覆写/更新了哪些核心状态、目前记忆库还剩多少条活跃记录。
