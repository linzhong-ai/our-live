"""
SessionStart 极速记忆唤醒钩子（纯 Python 标准库，<70ms）。
v1.3.0 升级：
- 读取当前 AI 专属的核心记忆与海马体近况，并对其执行零消耗过期归档；
- 严格以只读方式扫描共享根目录下其他 AI 伙伴的近期鲜活近况（默认最多 3 条，绝不注入对方 core_memory.md，防人设串台）；
- 绝不在启动时注入 portrait.md 正文（零多余 Token 占用）；
- 透传高水位睡眠压力提示（sleep_due）与多 AI 成长镜像册更新提示（portrait_due）。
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
    PEER_SESSION_TOP_K,
    PORTRAIT_PATH,
    PORTRAITS_DIR,
    SESSION_TOP_K,
)
from decay import calc_retention_score, now_utc  # noqa: E402
from store import MemoryStore  # noqa: E402


def build_startup_context() -> str:
    sections: list[str] = []
    now = now_utc()

    # 1. 自身长期核心皮层（agents/<agent_id>/core_memory.md）
    if CORE_MEMORY_PATH.exists():
        core_text = CORE_MEMORY_PATH.read_text(encoding="utf-8").strip()
        if core_text:
            sections.append(f"## [Our Live · 我的长期核心记忆（{AGENT_NAME}）]\n{core_text}")

    # 2. 自身海马体鲜活近况 + 零消耗自动归档 + 其他 AI 伙伴只读串门动态
    store: MemoryStore | None = None
    sleep_status: dict = {}
    portrait_status: dict = {}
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
            working_rows = store.list_memories(layer="working", limit=500)
            archive_rows = store.list_memories(layer="archive", limit=1000)
            archive_count = len(archive_rows)
            archive_cats = sorted({r.category for r in archive_rows})
        except Exception:
            store = None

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
        sections.append("## [Our Live · 我的近期海马体动态]\n" + "\n".join(lines))

    # 3. 跨 AI 伙伴近期只读动态（仅摘要最新几条工作记忆，绝不注入对方 core_memory.md 防串人设）
    peers = [a for a in store.list_agents() if not a["is_self"]] if store else []
    peer_highlights = store.get_peer_highlights(top_k=PEER_SESSION_TOP_K, now=now) if store else []
    if peer_highlights:
        p_lines = [
            f"- [来自 {h['agent_name']}（只读）| {h['category']} | 鲜活度 {h['retention']:.2f}] {h['content']}"
            for h in peer_highlights
        ]
        sections.append(
            "## [Our Live · 其他 AI 伙伴的近期动态（只读参考，勿串人设）]\n" + "\n".join(p_lines)
        )

    footer_notes: list[str] = []
    if peers:
        peer_desc = "、".join(f"{p['display_name']}（{p['working_count']} 条活跃记忆）" for p in peers)
        footer_notes.append(
            f"> 同目录其他 AI 记忆伙伴：{peer_desc}。"
            "如需跨 AI 语义检索或串门了解用户近期在别处的动态，请调用 `recall_memory(scope=\"all\")` 或 `read_peer_memories()`（严格只读，不可改写对方记忆，也勿冒充对方身份）。"
        )
    if archive_count > 0:
        cat_str = "、".join(archive_cats) if archive_cats else "综合"
        footer_notes.append(
            f"> 我的冷档案库现有 {archive_count} 条历史记忆（分类：{cat_str}）。"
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
