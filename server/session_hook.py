"""
SessionStart 极速记忆唤醒钩子（v1.4.0 · 纯 Python 标准库，<70ms）。
- 注入当前 AI 专属核心记忆、自我与关系手记（绝不透传其他 AI）及 Top-6 海马体近况；
- 严格只读附加同目录其他 AI 伙伴最新 3 条近况（绝不注入对方 core_memory.md / self_note.md / portrait.md 正文）；
- 单通知优先级闸门：单次开场最多浮出 1 条维护提醒（sleep > portrait > self_reflection），彻底杜绝提示词疲劳。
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
    AGENT_ID,
    AGENT_NAME,
    AGENTS_DIR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    CORE_MEMORY_PATH,
    DB_PATH,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    INJECT_SELF_NOTE_AT_START,
    PEER_SESSION_TOP_K,
    PORTRAIT_PATH,
    PORTRAITS_DIR,
    SELF_NOTE_PATH,
    SESSION_TOP_K,
)
from decay import calc_retention_score, now_utc  # noqa: E402
from store import MemoryStore  # noqa: E402


def build_startup_context() -> str:
    sections: list[str] = []
    now = now_utc()

    if CORE_MEMORY_PATH.exists():
        core_text = CORE_MEMORY_PATH.read_text(encoding="utf-8").strip()
        if core_text:
            sections.append(f"## [Our Live · 我的长期核心记忆（{AGENT_NAME}）]\n{core_text}")

    if INJECT_SELF_NOTE_AT_START and SELF_NOTE_PATH.exists():
        self_text = SELF_NOTE_PATH.read_text(encoding="utf-8").strip()
        if self_text:
            sections.append(f"## [Our Live · 我的自我认知与关系手记（{AGENT_NAME}）]\n{self_text}")

    store: MemoryStore | None = None
    sleep_status: dict = {}
    portrait_status: dict = {}
    self_reflection_status: dict = {}
    working_rows = []
    archive_count = 0
    archive_cats: list[str] = []

    if DB_PATH.exists() or (AGENTS_DIR is not None and AGENTS_DIR.exists()):
        try:
            store = MemoryStore(
                db_path=DB_PATH,
                core_path=CORE_MEMORY_PATH,
                portrait_path=PORTRAIT_PATH,
                portraits_dir=PORTRAITS_DIR,
                agent_id=AGENT_ID,
                agent_name=AGENT_NAME,
                agents_dir=AGENTS_DIR,
            )
            sleep_status = store.get_sleep_status(now=now, auto_prune=True)
            portrait_status = store.get_portrait_status()
            self_reflection_status = store.get_self_reflection_status()
            working_rows = store.list_memories(layer="working", limit=500)
            archive_rows = store.list_memories(layer="archive", limit=1000)
            archive_count = len(archive_rows)
            archive_cats = sorted({r.category for r in archive_rows})
        except Exception:
            store = None

    scored = []
    for row in working_rows:
        score = calc_retention_score(
            row.last_accessed,
            row.importance,
            row.access_count,
            now=now,
            base_days=BASE_STABILITY_DAYS,
            imp_factor=IMPORTANCE_STABILITY_FACTOR,
            acc_factor=ACCESS_STABILITY_FACTOR,
            is_anchor=row.category.lower() in ANCHOR_CATEGORIES,
            anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
            anchor_bonus=ANCHOR_RETENTION_BONUS,
        )
        if score >= FORGET_THRESHOLD:
            scored.append((score, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_working = scored[:SESSION_TOP_K]
    if top_working:
        lines = [f"- [#{r.id} | {r.category} | 鲜活度 {s:.2f}] {r.content}" for s, r in top_working]
        sections.append("## [Our Live · 我的近期海马体动态]\n" + "\n".join(lines))

    peers = [a for a in store.list_agents() if not a["is_self"]] if store else []
    peer_highlights = store.get_peer_highlights(top_k=PEER_SESSION_TOP_K, now=now) if store else []
    if peer_highlights:
        p_lines = [
            f"- [来自 {h['agent_name']}（只读）| {h['category']} | 鲜活度 {h['retention']:.2f}] {h['content']}"
            for h in peer_highlights
        ]
        sections.append("## [Our Live · 其他 AI 伙伴的近期动态（只读参考，勿串人设）]\n" + "\n".join(p_lines))

    footer_notes: list[str] = []
    if peers:
        peer_desc = "、".join(f"{p['display_name']}（{p['working_count']} 条）" for p in peers)
        footer_notes.append(
            f"> 同目录只读伙伴：{peer_desc}（可用 `recall_memory(scope=\"all\")` 或 `read_peer_memories()` 串门）。"
        )
    if archive_count > 0:
        cat_str = "、".join(archive_cats) if archive_cats else "综合"
        footer_notes.append(f"> 冷档案库现有 {archive_count} 条历史记忆（{cat_str}），可按需用 `recall_memory` 唤起。")
    if sleep_status.get("auto_archived_count", 0) > 0:
        footer_notes.append(f"> （本次启动已零消耗静默归档 {sleep_status['auto_archived_count']} 条过期琐事。）")

    # 单通知优先级闸门：单次开场最多浮出 1 条维护提醒（sleep > portrait > self_reflection），防提示词疲劳
    if sleep_status.get("sleep_due"):
        reason_str = "；".join(sleep_status.get("reasons", []))
        footer_notes.append(
            f"> [睡眠整理水位提示] 海马体已达整理水位（{reason_str}）。正事勿打断，请在闲聊或收尾时执行 `sleep-consolidate`。"
        )
    elif portrait_status.get("portrait_due"):
        p_reason = "；".join(portrait_status.get("reasons", []))
        footer_notes.append(
            f"> [成长镜像册更新提示] 深层记忆已积累显著演进（{p_reason}）。正事勿打断，可在闲聊或收尾时按 `user-portrait` 技能署名续写。"
        )
    elif self_reflection_status.get("self_reflection_due"):
        s_reason = "；".join(self_reflection_status.get("reasons", []))
        footer_notes.append(
            f"> [自我与关系手记自省提示] 近期积累了新的深层共鸣（{s_reason}）。正事勿打断，可在闲聊或收尾时按 `self-reflection` 技能自主评估（无质变可传 `keep_unchanged=True`）。"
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
    print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
