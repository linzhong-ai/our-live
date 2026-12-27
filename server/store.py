"""SQLite 记忆存储层、纯标准库惰性归档、高水位睡眠压力评估与核心皮层 Markdown 管理。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config import (
    ACCESS_STABILITY_FACTOR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    CORE_MEMORY_PATH,
    CORE_MEMORY_SOFT_LIMIT_CHARS,
    DB_PATH,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    PROMOTE_MIN_ACCESS,
    PROMOTE_MIN_IMPORTANCE,
    SLEEP_PROMOTE_THRESHOLD,
    SLEEP_WORKING_HIGH_WATERMARK,
    SLEEP_WRITES_THRESHOLD,
)
from decay import calc_retention_score, now_iso, now_utc


@dataclass
class MemoryRecord:
    id: int
    content: str
    category: str
    tags: str
    layer: str  # "working" | "archive"
    importance: int
    access_count: int
    created_at: str
    last_accessed: str
    embedding: bytes | None = None
    reviewed_at: str = ""


class MemoryStore:
    """基于 SQLite (WAL) 的本地记忆库（纯标准库，可被 Hook 与 MCP Server 共同毫秒级调用）。"""

    def __init__(self, db_path: Path = DB_PATH, core_path: Path = CORE_MEMORY_PATH) -> None:
        self.db_path = db_path
        self.core_path = core_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'general',
                    tags TEXT NOT NULL DEFAULT '',
                    layer TEXT NOT NULL DEFAULT 'working',
                    importance INTEGER NOT NULL DEFAULT 3,
                    access_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    last_accessed TEXT NOT NULL,
                    embedding BLOB,
                    reviewed_at TEXT NOT NULL DEFAULT ''
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_layer ON memories(layer);"
            )
            # 向后兼容 v1.0.0 旧库：若缺 reviewed_at 列则自动无损迁移
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(memories)").fetchall()
            }
            if "reviewed_at" not in cols:
                conn.execute(
                    "ALTER TABLE memories ADD COLUMN reviewed_at TEXT NOT NULL DEFAULT '';"
                )

            # 元数据状态表（用于零定时任务的高水位睡眠压力追踪）
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO meta (key, value) VALUES ('writes_since_sleep', '0');"
            )
            conn.execute(
                "INSERT OR IGNORE INTO meta (key, value) VALUES ('last_sleep_at', '');"
            )

    def _get_meta(self, conn: sqlite3.Connection, key: str, default: str = "") -> str:
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def _set_meta(self, conn: sqlite3.Connection, key: str, value: str) -> None:
        conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
            (key, value),
        )

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> MemoryRecord:
        keys = row.keys()
        return MemoryRecord(
            id=row["id"],
            content=row["content"],
            category=row["category"],
            tags=row["tags"],
            layer=row["layer"],
            importance=row["importance"],
            access_count=row["access_count"],
            created_at=row["created_at"],
            last_accessed=row["last_accessed"],
            embedding=row["embedding"],
            reviewed_at=row["reviewed_at"] if "reviewed_at" in keys else "",
        )

    def add_memory(
        self,
        content: str,
        embedding: bytes | None,
        importance: int = 3,
        tags: str = "",
        category: str = "general",
        layer: str = "working",
        created_at: str | None = None,
        last_accessed: str | None = None,
    ) -> MemoryRecord:
        ts = created_at or now_iso()
        la = last_accessed or ts
        imp = max(1, min(5, int(importance)))
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO memories
                    (content, category, tags, layer, importance, access_count, created_at, last_accessed, embedding, reviewed_at)
                VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, '')
                """,
                (content.strip(), category.strip() or "general", tags.strip(), layer, imp, ts, la, embedding),
            )
            mem_id = int(cur.lastrowid)
            if layer == "working":
                prev = int(self._get_meta(conn, "writes_since_sleep", "0") or 0)
                self._set_meta(conn, "writes_since_sleep", str(prev + 1))
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (mem_id,)).fetchone()
        return self._row_to_record(row)

    def get_memory(self, memory_id: int) -> MemoryRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return self._row_to_record(row) if row else None

    def list_memories(self, layer: str | None = None, limit: int = 500) -> list[MemoryRecord]:
        with self._connect() as conn:
            if layer:
                rows = conn.execute(
                    "SELECT * FROM memories WHERE layer = ? ORDER BY last_accessed DESC LIMIT ?",
                    (layer, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM memories ORDER BY last_accessed DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [self._row_to_record(r) for r in rows]

    def update_memory(
        self,
        memory_id: int,
        content: str | None = None,
        embedding: bytes | None = None,
        importance: int | None = None,
        tags: str | None = None,
        category: str | None = None,
        layer: str | None = None,
    ) -> MemoryRecord | None:
        existing = self.get_memory(memory_id)
        if not existing:
            return None

        new_content = content.strip() if content is not None else existing.content
        new_emb = embedding if embedding is not None else existing.embedding
        new_imp = max(1, min(5, int(importance))) if importance is not None else existing.importance
        new_tags = tags.strip() if tags is not None else existing.tags
        new_cat = category.strip() if category is not None else existing.category
        new_layer = layer if layer in ("working", "archive") else existing.layer
        # 内容发生实质变化时清除审阅标记，使其有机会在下一次睡眠蒸馏中被重新评估
        new_reviewed = "" if (content is not None and new_content != existing.content) else existing.reviewed_at

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE memories
                SET content = ?, embedding = ?, importance = ?, tags = ?, category = ?, layer = ?, last_accessed = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (new_content, new_emb, new_imp, new_tags, new_cat, new_layer, now_iso(), new_reviewed, memory_id),
            )
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return self._row_to_record(row)

    def touch_memory(self, memory_id: int, wake_archived: bool = False) -> None:
        """回忆命中后的赫布强化：access_count + 1 并刷新最近访问时间。"""
        with self._connect() as conn:
            if wake_archived:
                conn.execute(
                    """
                    UPDATE memories
                    SET access_count = access_count + 1,
                        last_accessed = ?,
                        layer = CASE WHEN access_count + 1 >= 2 THEN 'working' ELSE layer END
                    WHERE id = ?
                    """,
                    (now_iso(), memory_id),
                )
            else:
                conn.execute(
                    "UPDATE memories SET access_count = access_count + 1, last_accessed = ? WHERE id = ?",
                    (now_iso(), memory_id),
                )

    def archive_memory(self, memory_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("UPDATE memories SET layer = 'archive' WHERE id = ?", (memory_id,))
            return cur.rowcount > 0

    def delete_memory(self, memory_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            return cur.rowcount > 0

    def auto_prune_decayed(self, now: datetime | None = None) -> list[dict]:
        """
        第一级零消耗自动维护：纯本地把保留分低于 FORGET_THRESHOLD 的过期琐事静默归档到 archive 冷库。
        不调用大模型、不消耗额度、不依赖后台定时任务。
        """
        ref_now = now or now_utc()
        pruned: list[dict] = []
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, content, category, importance, access_count, last_accessed "
                "FROM memories WHERE layer = 'working'"
            ).fetchall()
            to_archive_ids: list[int] = []
            for r in rows:
                is_anchor = str(r["category"]).lower() in ANCHOR_CATEGORIES
                ret = calc_retention_score(
                    r["last_accessed"],
                    r["importance"],
                    r["access_count"],
                    now=ref_now,
                    base_days=BASE_STABILITY_DAYS,
                    imp_factor=IMPORTANCE_STABILITY_FACTOR,
                    acc_factor=ACCESS_STABILITY_FACTOR,
                    is_anchor=is_anchor,
                    anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
                    anchor_bonus=ANCHOR_RETENTION_BONUS,
                )
                if ret < FORGET_THRESHOLD:
                    to_archive_ids.append(int(r["id"]))
                    pruned.append(
                        {
                            "id": int(r["id"]),
                            "category": r["category"],
                            "retention": ret,
                            "content": r["content"],
                        }
                    )
            if to_archive_ids:
                conn.executemany(
                    "UPDATE memories SET layer = 'archive' WHERE id = ?",
                    [(mid,) for mid in to_archive_ids],
                )
        return pruned

    def get_sleep_status(self, now: datetime | None = None, auto_prune: bool = False) -> dict:
        """
        第二级纯高水位睡眠压力评估（彻底去掉死板的自然日历时间门槛）：
        满足以下任一条件即标记 sleep_due=True：
          1. writes_since_sleep >= SLEEP_WRITES_THRESHOLD（默认 6 条新写入）
          2. unreviewed_promote_count >= SLEEP_PROMOTE_THRESHOLD（默认 3 条尚未审阅的高价值/高频候选）
          3. working_count >= SLEEP_WORKING_HIGH_WATERMARK（默认 12 条）且 writes_since_sleep >= 2
        """
        ref_now = now or now_utc()
        auto_archived = self.auto_prune_decayed(now=ref_now) if auto_prune else []

        with self._connect() as conn:
            writes_since_sleep = int(self._get_meta(conn, "writes_since_sleep", "0") or 0)
            last_sleep_at = self._get_meta(conn, "last_sleep_at", "")
            working_rows = conn.execute(
                "SELECT id, category, importance, access_count, reviewed_at FROM memories WHERE layer = 'working'"
            ).fetchall()

        working_count = len(working_rows)
        unreviewed_promote = [
            r
            for r in working_rows
            if not r["reviewed_at"]
            and (
                r["importance"] >= PROMOTE_MIN_IMPORTANCE
                or r["access_count"] >= PROMOTE_MIN_ACCESS
                or str(r["category"]).lower() in ANCHOR_CATEGORIES
            )
        ]
        unreviewed_promote_count = len(unreviewed_promote)

        reasons: list[str] = []
        if writes_since_sleep >= SLEEP_WRITES_THRESHOLD:
            reasons.append(f"自上次整理后新增 {writes_since_sleep} 条记忆（阈值 {SLEEP_WRITES_THRESHOLD}）")
        if unreviewed_promote_count >= SLEEP_PROMOTE_THRESHOLD:
            reasons.append(f"有 {unreviewed_promote_count} 条待晋升的高价值记忆（阈值 {SLEEP_PROMOTE_THRESHOLD}）")
        if working_count >= SLEEP_WORKING_HIGH_WATERMARK and writes_since_sleep >= 2:
            reasons.append(f"海马体活跃条目达 {working_count} 条高水位（阈值 {SLEEP_WORKING_HIGH_WATERMARK}）")

        return {
            "sleep_due": len(reasons) > 0,
            "reasons": reasons,
            "working_count": working_count,
            "writes_since_sleep": writes_since_sleep,
            "unreviewed_promote_count": unreviewed_promote_count,
            "last_sleep_at": last_sleep_at,
            "auto_archived_count": len(auto_archived),
            "thresholds": {
                "writes": SLEEP_WRITES_THRESHOLD,
                "promote": SLEEP_PROMOTE_THRESHOLD,
                "working_high_watermark": SLEEP_WORKING_HIGH_WATERMARK,
            },
        }

    def mark_sleep_completed(self) -> str:
        """睡眠重放完成后重置写入计数并为当前海马体条目打上已审阅时间戳，防止死循环重复触发。"""
        ts = now_iso()
        with self._connect() as conn:
            self._set_meta(conn, "last_sleep_at", ts)
            self._set_meta(conn, "writes_since_sleep", "0")
            conn.execute(
                "UPDATE memories SET reviewed_at = ? WHERE layer = 'working'",
                (ts,),
            )
        return ts

    def read_core_memory(self) -> str:
        if not self.core_path.exists():
            return ""
        return self.core_path.read_text(encoding="utf-8").strip()

    def write_core_memory(self, new_content: str) -> dict:
        self.core_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned = new_content.strip() + "\n"
        self.core_path.write_text(cleaned, encoding="utf-8")
        char_count = len(cleaned.strip())
        over_limit = (
            CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and char_count > CORE_MEMORY_SOFT_LIMIT_CHARS
        )
        return {
            "path": str(self.core_path),
            "char_count": char_count,
            "over_soft_limit": over_limit,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
        }

    def get_stats(self, auto_prune: bool = False) -> dict:
        sleep_status = self.get_sleep_status(auto_prune=auto_prune)
        with self._connect() as conn:
            w_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'working'").fetchone()[0]
            a_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'archive'").fetchone()[0]
            cats = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT category FROM memories ORDER BY category"
                ).fetchall()
            ]
        core_text = self.read_core_memory()
        core_chars = len(core_text)
        return {
            "data_dir": str(self.db_path.parent),
            "core_memory_chars": core_chars,
            "core_memory_soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "core_over_soft_limit": (
                CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and core_chars > CORE_MEMORY_SOFT_LIMIT_CHARS
            ),
            "working_count": w_cnt,
            "archive_count": a_cnt,
            "categories": cats,
            "sleep_status": sleep_status,
        }
