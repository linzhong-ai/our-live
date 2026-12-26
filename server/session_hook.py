"""
SessionStart 极速记忆唤醒钩子（纯 Python 标准库，<50ms）。
严禁导入 numpy / jieba / onnxruntime，确保新对话零卡顿。
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")

# 确保能导入同目录的 config 与 decay
SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from config import (  # noqa: E402
    ACCESS_STABILITY_FACTOR,
    BASE_STABILITY_DAYS,
    CORE_MEMORY_PATH,
    DB_PATH,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    SESSION_TOP_K,
)
from decay import calc_retention_score, now_utc  # noqa: E402


def build_startup_context() -> str:
    sections: list[str] = []

    # 1. 第一层：长期核心皮层（core_memory.md）
    if CORE_MEMORY_PATH.exists():
        core_text = CORE_MEMORY_PATH.read_text(encoding="utf-8").strip()
        if core_text:
            sections.append(f"## [Our Live · 长期核心记忆]\n{core_text}")

    # 2. 第二层：海马体鲜活近况（SQLite + 遗忘曲线排序）
    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(str(DB_PATH), timeout=2.0)
            conn.row_factory = sqlite3.Row
            working_rows = conn.execute(
                "SELECT id, content, category, tags, importance, access_count, last_accessed "
                "FROM memories WHERE layer = 'working'"
            ).fetchall()
            archive_count = conn.execute(
                "SELECT COUNT(*) FROM memories WHERE layer = 'archive'"
            ).fetchone()[0]
            archive_cats = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT category FROM memories WHERE layer = 'archive' ORDER BY category"
                ).fetchall()
            ]
            conn.close()
        except Exception:
            working_rows, archive_count, archive_cats = [], 0, []

        now = now_utc()
        scored = []
        for row in working_rows:
            score = calc_retention_score(
                row["last_accessed"],
                row["importance"],
                row["access_count"],
                now=now,
                base_days=BASE_STABILITY_DAYS,
                imp_factor=IMPORTANCE_STABILITY_FACTOR,
                acc_factor=ACCESS_STABILITY_FACTOR,
            )
            if score >= FORGET_THRESHOLD:
                scored.append((score, row))

        scored.sort(key=lambda x: x[0], reverse=True)
        top_working = scored[:SESSION_TOP_K]
        if top_working:
            lines = [
                f"- [#{r['id']} | {r['category']} | 鲜活度 {s:.2f}] {r['content']}"
                for s, r in top_working
            ]
            sections.append("## [Our Live · 近期海马体动态]\n" + "\n".join(lines))

        if archive_count > 0:
            cat_str = "、".join(archive_cats) if archive_cats else "综合"
            sections.append(
                f"> 冷档案库现有 {archive_count} 条历史记忆（分类：{cat_str}）。"
                "如需深挖细节或跨词联想，请调用 `recall_memory` 工具。"
            )

    return "\n\n".join(sections)


def main() -> None:
    # 消费 stdin（遵循 Hook 输入契约）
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
