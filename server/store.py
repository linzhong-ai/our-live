"""SQLite 记忆存储层与核心皮层 Markdown 文件管理。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from config import CORE_MEMORY_PATH, CORE_MEMORY_SOFT_LIMIT_CHARS, DB_PATH
from decay import now_iso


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


class MemoryStore:
    """基于 SQLite (WAL) 的本地记忆库，兼顾高并发读取与零外部服务依赖。"""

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
                    embedding BLOB
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_memories_layer ON memories(layer);"
            )

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> MemoryRecord:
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
                    (content, category, tags, layer, importance, access_count, created_at, last_accessed, embedding)
                VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?)
                """,
                (content.strip(), category.strip() or "general", tags.strip(), layer, imp, ts, la, embedding),
            )
            mem_id = int(cur.lastrowid)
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

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE memories
                SET content = ?, embedding = ?, importance = ?, tags = ?, category = ?, layer = ?, last_accessed = ?
                WHERE id = ?
                """,
                (new_content, new_emb, new_imp, new_tags, new_cat, new_layer, now_iso(), memory_id),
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

    def read_core_memory(self) -> str:
        if not self.core_path.exists():
            return ""
        return self.core_path.read_text(encoding="utf-8").strip()

    def write_core_memory(self, new_content: str) -> dict:
        self.core_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned = new_content.strip() + "\n"
        self.core_path.write_text(cleaned, encoding="utf-8")
        char_count = len(cleaned.strip())
        return {
            "path": str(self.core_path),
            "char_count": char_count,
            "over_soft_limit": char_count > CORE_MEMORY_SOFT_LIMIT_CHARS,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
        }

    def get_stats(self) -> dict:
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
        return {
            "data_dir": str(self.db_path.parent),
            "core_memory_chars": len(core_text),
            "working_count": w_cnt,
            "archive_count": a_cnt,
            "categories": cats,
        }
