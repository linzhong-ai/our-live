"""
SessionStart 极速记忆唤醒钩子（纯 Python 标准库，<60ms）。
v1.2.0 升级：
- 自动零成本静默归档保留分 < 0.25 的过期琐事至冷库；
- 透传高水位睡眠压力提示（sleep_due）与多 AI 成长镜像册更新提示（portrait_due）；
- 绝不在启动时强行注入 portrait.md 正文（零多余 Token 占用，绝不干扰工作上下文）。
严禁导入 numpy / jieba / onnxruntime，确保新对话零卡顿。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")

SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from config import (  # noqa: E402
    ACCESS_STABILITY_FACTOR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    CORE_MEMORY_PATH,
    DB_PATH,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    SESSION_TOP_K,
)
from decay import calc_retention_score, now_utc  # noqa: E402
from store import MemoryStore  # noqa: E402


def build_startup_context() -> str:
    sections: list[str] = []

    # 1. 第一层：长期核心皮层（core_memory.md）
    if CORE_MEMORY_PATH.exists():
        core_text = CORE_MEMORY_PATH.read_text(encoding="utf-8").strip()
        if core_text:
            sections.append(f"## [Our Live · 长期核心记忆]\n{core_text}")

    # 2. 第二层：海马体鲜活近况 + 零消耗自动归档 + 级联水位评估（睡眠 & 成长镜像册）
    if DB_PATH.exists():
        try:
            store = MemoryStore(db_path=DB_PATH, core_path=CORE_MEMORY_PATH)
            now = now_utc()
            sleep_status = store.get_sleep_status(now=now, auto_prune=True)
            portrait_status = store.get_portrait_status()
            working_rows = store.list_memories(layer="working", limit=500)
            archive_rows = store.list_memories(layer="archive", limit=1000)
            archive_count = len(archive_rows)
            archive_cats = sorted({r.category for r in archive_rows})
        except Exception:
            working_rows, archive_count, archive_cats = [], 0, []
            sleep_status, portrait_status = {}, {}
            now = now_utc()

        scored = []
        for row in working_rows:
            is_anchor = row.category.lower() in ANCHOR_CATEGORIES
            score = calc_retention_score(
                row.last_accessed,
                row.importance,
                row.access_count,
                now=now,
                base_days=BASE_STABILITY_DAYS,
                imp_factor=IMPORTANCE_STABILITY_FACTOR,
                acc_factor=ACCESS_STABILITY_FACTOR,
                is_anchor=is_anchor,
                anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
                anchor_bonus=ANCHOR_RETENTION_BONUS,
            )
            if score >= FORGET_THRESHOLD:
                scored.append((score, row))

        scored.sort(key=lambda x: x[0], reverse=True)
        top_working = scored[:SESSION_TOP_K]
        if top_working:
            lines = [
                f"- [#{r.id} | {r.category} | 鲜活度 {s:.2f}] {r.content}"
                for s, r in top_working
            ]
            sections.append("## [Our Live · 近期海马体动态]\n" + "\n".join(lines))

        footer_notes: list[str] = []
        if archive_count > 0:
            cat_str = "、".join(archive_cats) if archive_cats else "综合"
            footer_notes.append(
                f"> 冷档案库现有 {archive_count} 条历史记忆（分类：{cat_str}）。"
                "如需深挖细节或跨词联想，请调用 `recall_memory` 工具。"
            )
        if sleep_status.get("auto_archived_count", 0) > 0:
            footer_notes.append(
                f"> （本次启动已零消耗自动将 {sleep_status['auto_archived_count']} 条低于遗忘阈值的过期琐事沉入冷库。）"
            )
        if sleep_status.get("sleep_due"):
            reason_str = "；".join(sleep_status.get("reasons", []))
            footer_notes.append(
                f"> [睡眠整理水位提示] 海马体已达整理水位（{reason_str}）。"
                "请遵守场景隔离原则：切勿在用户专注调试/写代码时打断；请在闲聊或任务自然收尾时顺手提醒或执行一次 `sleep-consolidate`。"
            )
        if portrait_status.get("portrait_due"):
            p_reason = "；".join(portrait_status.get("reasons", []))
            footer_notes.append(
                f"> [成长镜像册更新提示] 深层记忆已积累显著演进（{p_reason}）。"
                "切勿在正事/调试时打断；可在日常闲聊或自然收尾时由你执笔并清晰署名，执行 `user-portrait` 技能为成长镜像册续写新一页。"
            )
        if footer_notes:
            sections.append("\n".join(footer_notes))

    return "\n\n".join(sections)


def main() -> None:
    _ = sys.stdin.read()
    text = build_startup_context()
    if not text.strip():
        print("{}")
        return
    output = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": text,
                }
            }
        ]
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
