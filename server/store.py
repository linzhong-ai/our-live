"""SQLite 记忆存储层、纯标准库惰性归档、高水位睡眠压力与多 AI 成长镜像册管理（v1.2.0）。"""

from __future__ import annotations

import difflib
import re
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
    PORTRAIT_ANCHORS_THRESHOLD,
    PORTRAIT_CORE_UPDATES_THRESHOLD,
    PORTRAIT_MIN_CORE_CHANGE_RATIO,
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

    def __init__(
        self,
        db_path: Path = DB_PATH,
        core_path: Path = CORE_MEMORY_PATH,
        portrait_path: Path | None = None,
        portraits_dir: Path | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.core_path = Path(core_path)
        base_dir = self.core_path.parent
        self.portrait_path = Path(portrait_path) if portrait_path else (base_dir / "portrait.md")
        self.portraits_dir = Path(portraits_dir) if portraits_dir else (base_dir / "portraits")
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
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(memories)").fetchall()
            }
            if "reviewed_at" not in cols:
                conn.execute(
                    "ALTER TABLE memories ADD COLUMN reviewed_at TEXT NOT NULL DEFAULT '';"
                )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            defaults = [
                ("writes_since_sleep", "0"),
                ("last_sleep_at", ""),
                ("effective_core_updates_since_portrait", "0"),
                ("anchors_since_portrait", "0"),
                ("last_portrait_at", ""),
                ("last_portrait_author", ""),
            ]
            conn.executemany(
                "INSERT OR IGNORE INTO meta (key, value) VALUES (?, ?);",
                defaults,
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
        cat = category.strip() or "general"
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO memories
                    (content, category, tags, layer, importance, access_count, created_at, last_accessed, embedding, reviewed_at)
                VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, '')
                """,
                (content.strip(), cat, tags.strip(), layer, imp, ts, la, embedding),
            )
            mem_id = int(cur.lastrowid)
            if layer == "working":
                prev = int(self._get_meta(conn, "writes_since_sleep", "0") or 0)
                self._set_meta(conn, "writes_since_sleep", str(prev + 1))
                if cat.lower() in ANCHOR_CATEGORIES:
                    prev_a = int(self._get_meta(conn, "anchors_since_portrait", "0") or 0)
                    self._set_meta(conn, "anchors_since_portrait", str(prev_a + 1))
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
        """第一级零消耗自动维护：纯本地把保留分 < FORGET_THRESHOLD 的过期琐事静默归档到 archive 冷库。"""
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
        """第二级纯高水位睡眠压力评估（无自然日历时间门槛）。"""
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
        """睡眠重放完成后重置写入计数并标记当前海马体条目已审阅。"""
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
        old_text = self.read_core_memory()
        self.core_path.parent.mkdir(parents=True, exist_ok=True)
        new_clean = new_content.strip()
        self.core_path.write_text(new_clean + "\n", encoding="utf-8")
        char_count = len(new_clean)
        over_limit = (
            CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and char_count > CORE_MEMORY_SOFT_LIMIT_CHARS
        )

        # 防单次大改打爆：按实质变化率判断是否计入 +1 轮有效深层记忆更新（单次上限 +1）
        if not old_text and new_clean:
            change_ratio = 1.0
        elif old_text == new_clean:
            change_ratio = 0.0
        else:
            change_ratio = round(1.0 - difflib.SequenceMatcher(None, old_text, new_clean).ratio(), 4)

        counted_effective = change_ratio >= PORTRAIT_MIN_CORE_CHANGE_RATIO
        if counted_effective:
            with self._connect() as conn:
                prev_u = int(self._get_meta(conn, "effective_core_updates_since_portrait", "0") or 0)
                self._set_meta(conn, "effective_core_updates_since_portrait", str(prev_u + 1))

        return {
            "path": str(self.core_path),
            "char_count": char_count,
            "over_soft_limit": over_limit,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "change_ratio": change_ratio,
            "counted_as_effective_update": counted_effective,
            "portrait_status": self.get_portrait_status(),
        }

    # --- 第三级：多 AI 署名「成长镜像册（User Portrait）」管理 ---

    def list_portrait_snapshots(self) -> list[dict]:
        if not self.portraits_dir.exists():
            return []
        files = sorted(self.portraits_dir.glob("*.md"), key=lambda p: p.name, reverse=True)
        out: list[dict] = []
        for f in files:
            first_lines = f.read_text(encoding="utf-8").splitlines()[:6]
            author = ""
            for ln in first_lines:
                if "执笔" in ln or "Author" in ln:
                    author = ln.strip("- *> ")
                    break
            out.append(
                {
                    "filename": f.name,
                    "size_bytes": f.stat().st_size,
                    "header_hint": author,
                }
            )
        return out

    def get_portrait_status(self) -> dict:
        """
        第三级级联触发评估（防单次大改打爆，无死板日历锁）：
          条件 A：自上次画像以来深层核心记忆累计经历 >= 3 轮实质更新（单次最多 +1）；
          条件 B：自上次画像以来新沉淀 >= 4 条情感锚点 且 至少经历 >= 1 轮实质深层记忆更新。
        """
        with self._connect() as conn:
            eff_updates = int(self._get_meta(conn, "effective_core_updates_since_portrait", "0") or 0)
            anchors = int(self._get_meta(conn, "anchors_since_portrait", "0") or 0)
            last_at = self._get_meta(conn, "last_portrait_at", "")
            last_author = self._get_meta(conn, "last_portrait_author", "")

        reasons: list[str] = []
        if eff_updates >= PORTRAIT_CORE_UPDATES_THRESHOLD:
            reasons.append(
                f"深层核心记忆已累计经历 {eff_updates} 轮实质更新（阈值 {PORTRAIT_CORE_UPDATES_THRESHOLD} 轮）"
            )
        if anchors >= PORTRAIT_ANCHORS_THRESHOLD and eff_updates >= 1:
            reasons.append(
                f"已沉淀 {anchors} 条新情感锚点且经过 {eff_updates} 轮深层更新（阈值 {PORTRAIT_ANCHORS_THRESHOLD} 条）"
            )

        snaps = self.list_portrait_snapshots()
        return {
            "portrait_due": len(reasons) > 0,
            "reasons": reasons,
            "has_portrait": self.portrait_path.exists(),
            "effective_core_updates": eff_updates,
            "anchors_since_portrait": anchors,
            "last_portrait_at": last_at,
            "last_portrait_author": last_author,
            "snapshot_count": len(snaps),
            "thresholds": {
                "effective_core_updates": PORTRAIT_CORE_UPDATES_THRESHOLD,
                "anchors_with_core_update": PORTRAIT_ANCHORS_THRESHOLD,
                "min_core_change_ratio": PORTRAIT_MIN_CORE_CHANGE_RATIO,
            },
        }

    def read_portrait(self, include_history: bool = False) -> dict:
        text = self.portrait_path.read_text(encoding="utf-8").strip() if self.portrait_path.exists() else ""
        res: dict = {
            "path": str(self.portrait_path),
            "exists": bool(text),
            "chars": len(text),
            "content": text,
            "portrait_status": self.get_portrait_status(),
        }
        if include_history:
            res["snapshots"] = self.list_portrait_snapshots()
        return res

    @staticmethod
    def _safe_author_slug(author: str) -> str:
        cleaned = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "-", author.strip())
        cleaned = cleaned.strip("-._")
        return cleaned[:40] or "AI"

    def write_portrait(self, content: str, author: str, summary: str = "") -> dict:
        author_clean = author.strip()
        if not author_clean:
            raise ValueError("必须填写执笔 AI 署名（author），例如 'Gemini (Antigravity)' 或 'Claude Code'。")

        body = content.strip()
        ts_iso = now_iso()
        local_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        file_stamp = datetime.now().strftime("%Y-%m-%d_%H%M")

        meta_lines = [
            f"> **执笔 AI / 平台**：{author_clean}",
            f"> **侧写时间**：{local_date}",
        ]
        if summary.strip():
            meta_lines.append(f"> **本页变化摘要**：{summary.strip()}")
        meta_lines.append(
            "> **流动声明**：本页仅代表执笔 AI 截至此刻基于真实记忆所看见的你，绝非固定标签，欢迎随时推翻或由不同 AI 续写新视角。"
        )

        # 若正文尚未包含署名头部，自动加上清晰统一的署名元信息栏
        if "执笔 AI" not in body[:240]:
            full_doc = "\n".join(meta_lines) + "\n\n" + body + "\n"
        else:
            full_doc = body + "\n"

        self.portrait_path.parent.mkdir(parents=True, exist_ok=True)
        self.portraits_dir.mkdir(parents=True, exist_ok=True)
        self.portrait_path.write_text(full_doc, encoding="utf-8")

        # 永久归档一份带日期和 AI 署名的不可变快照（绝不覆盖历代视角）
        slug = self._safe_author_slug(author_clean)
        snap_name = f"{file_stamp}_{slug}.md"
        snap_path = self.portraits_dir / snap_name
        seq = 2
        while snap_path.exists():
            snap_name = f"{file_stamp}_{slug}_{seq}.md"
            snap_path = self.portraits_dir / snap_name
            seq += 1
        snap_path.write_text(full_doc, encoding="utf-8")

        with self._connect() as conn:
            self._set_meta(conn, "effective_core_updates_since_portrait", "0")
            self._set_meta(conn, "anchors_since_portrait", "0")
            self._set_meta(conn, "last_portrait_at", ts_iso)
            self._set_meta(conn, "last_portrait_author", author_clean)

        return {
            "action": "portrait_updated",
            "author": author_clean,
            "path": str(self.portrait_path),
            "snapshot_file": snap_name,
            "snapshot_path": str(snap_path),
            "chars": len(full_doc.strip()),
            "portrait_status": self.get_portrait_status(),
        }

    def read_portrait_snapshot(self, filename: str) -> dict:
        safe_name = Path(filename).name
        if safe_name != filename or not safe_name.endswith(".md"):
            return {"error": "非法快照文件名，仅允许读取 portraits/ 目录下的 .md 文件。"}
        target = self.portraits_dir / safe_name
        if not target.exists():
            return {"error": f"未找到快照文件：{safe_name}"}
        text = target.read_text(encoding="utf-8").strip()
        return {
            "filename": safe_name,
            "path": str(target),
            "chars": len(text),
            "content": text,
        }

    def get_stats(self, auto_prune: bool = False) -> dict:
        sleep_status = self.get_sleep_status(auto_prune=auto_prune)
        portrait_status = self.get_portrait_status()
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
            "portrait_status": portrait_status,
        }
