"""SQLite 记忆存储层、纯标准库惰性归档、高水位睡眠、多 AI 独立日记本（自写+跨 AI 只读串门）与共享成长镜像册管理（v1.3.0）。"""

from __future__ import annotations

import difflib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config import (
    ACCESS_STABILITY_FACTOR,
    AGENT_ID,
    AGENT_NAME,
    AGENTS_DIR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    CORE_MEMORY_PATH,
    CORE_MEMORY_SOFT_LIMIT_CHARS,
    DB_PATH,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    OUR_LIVE_HOME,
    PEER_SESSION_TOP_K,
    PORTRAIT_ANCHORS_THRESHOLD,
    PORTRAIT_CORE_UPDATES_THRESHOLD,
    PORTRAIT_MIN_CORE_CHANGE_RATIO,
    PORTRAIT_PATH,
    PORTRAITS_DIR,
    PROMOTE_MIN_ACCESS,
    PROMOTE_MIN_IMPORTANCE,
    SLEEP_PROMOTE_THRESHOLD,
    SLEEP_WORKING_HIGH_WATERMARK,
    SLEEP_WRITES_THRESHOLD,
    sanitize_agent_id,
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
    """
    基于 SQLite (WAL) 的本地记忆库（纯标准库，可被 Hook 与 MCP Server 共同毫秒级调用）。
    v1.3.0 权限隔离架构：
    - 对自身目录（agents/<agent_id>/）拥有完整读写权限；
    - 对同一根目录下其他 AI 伙伴目录（agents/<peer_id>/）严格采用 SQLite mode=ro + query_only 只读访问；
    - 对根目录成长镜像册（portrait.md / portraits/）采用多 AI 署名共写 + 历史永不覆盖模式。
    """

    def __init__(
        self,
        db_path: Path | None = None,
        core_path: Path | None = None,
        portrait_path: Path | None = None,
        portraits_dir: Path | None = None,
        agent_id: str | None = None,
        agent_name: str | None = None,
        agents_dir: Path | None = ...,  # type: ignore[assignment]
    ) -> None:
        custom_paths = db_path is not None or core_path is not None
        self.db_path = Path(db_path) if db_path is not None else Path(DB_PATH)
        self.core_path = Path(core_path) if core_path is not None else Path(CORE_MEMORY_PATH)
        base_dir = self.core_path.parent

        if portrait_path is not None:
            self.portrait_path = Path(portrait_path)
        elif custom_paths:
            self.portrait_path = base_dir / "portrait.md"
        else:
            self.portrait_path = Path(PORTRAIT_PATH)

        if portraits_dir is not None:
            self.portraits_dir = Path(portraits_dir)
        elif custom_paths:
            self.portraits_dir = base_dir / "portraits"
        else:
            self.portraits_dir = Path(PORTRAITS_DIR)

        self.agent_id = sanitize_agent_id(agent_id) if agent_id is not None else AGENT_ID
        self.agent_name = (agent_name.strip() if agent_name else "") or (
            self.agent_id if agent_id is not None else AGENT_NAME
        )

        if agents_dir is ...:
            self.agents_dir: Path | None = None if custom_paths else AGENTS_DIR
        else:
            self.agents_dir = Path(agents_dir) if agents_dir is not None else None

        self.agent_meta_path = base_dir / "agent.json"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()
        if self.agents_dir is not None:
            self._write_agent_meta()

    def _write_agent_meta(self) -> None:
        """在自身目录下维护 agent.json，便于其他 AI 串门时显示清晰可读的伙伴名。"""
        try:
            existing = {}
            if self.agent_meta_path.exists():
                existing = json.loads(self.agent_meta_path.read_text(encoding="utf-8"))
            payload = {
                "agent_id": self.agent_id,
                "display_name": self.agent_name,
                "created_at": existing.get("created_at") or now_iso(),
                "updated_at": now_iso(),
            }
            if (
                existing.get("agent_id") != payload["agent_id"]
                or existing.get("display_name") != payload["display_name"]
                or not self.agent_meta_path.exists()
            ):
                self.agent_meta_path.write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
        except Exception:
            pass

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    @staticmethod
    def _connect_readonly(peer_db: Path) -> sqlite3.Connection:
        """严格以 SQLite 只读 URI + query_only 模式打开其他 AI 的数据库，物理杜绝误写。"""
        uri = f"file:{peer_db.resolve().as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=3.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only=ON;")
        conn.execute("PRAGMA busy_timeout=3000;")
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
        """回忆命中后的赫布强化：仅操作自身数据库，access_count + 1 并刷新最近访问时间。"""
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
        """第一级零消耗自动维护：仅对自身数据库将保留分 < FORGET_THRESHOLD 的过期琐事静默归档。"""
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
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "path": str(self.core_path),
            "char_count": char_count,
            "over_soft_limit": over_limit,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "change_ratio": change_ratio,
            "counted_as_effective_update": counted_effective,
            "portrait_status": self.get_portrait_status(),
        }

    # --- 多 AI 独立日记本发现与严格只读串门（Peer-Read） ---

    @staticmethod
    def _read_agent_display_name(agent_dir: Path) -> str:
        meta_file = agent_dir / "agent.json"
        if meta_file.exists():
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                name = str(data.get("display_name", "")).strip()
                if name:
                    return name
            except Exception:
                pass
        return agent_dir.name

    def _validate_peer_dir(self, agent_id: str) -> Path | None:
        if not self.agents_dir or not self.agents_dir.exists():
            return None
        safe_id = Path(agent_id).name
        if not safe_id or safe_id != agent_id or safe_id in (".", ".."):
            return None
        target = self.agents_dir / safe_id
        if not target.is_dir():
            return None
        try:
            target.resolve().relative_to(self.agents_dir.resolve())
        except ValueError:
            return None
        return target

    def list_agents(self) -> list[dict]:
        """列出共享根目录下全部 AI 伙伴的记忆本概况（标注自身 read_write 与其他伙伴 read_only）。"""
        agents: list[dict] = []
        if not self.agents_dir or not self.agents_dir.exists():
            # 兼容单目录模式
            with self._connect() as conn:
                w_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'working'").fetchone()[0]
                a_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'archive'").fetchone()[0]
                last_act = conn.execute("SELECT MAX(last_accessed) FROM memories").fetchone()[0] or ""
            return [
                {
                    "agent_id": self.agent_id,
                    "display_name": self.agent_name,
                    "is_self": True,
                    "access": "read_write",
                    "working_count": w_cnt,
                    "archive_count": a_cnt,
                    "core_chars": len(self.read_core_memory()),
                    "last_activity": last_act,
                    "dir": str(self.db_path.parent),
                }
            ]

        for entry in sorted(self.agents_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir():
                continue
            aid = entry.name
            is_self = aid == self.agent_id
            db_file = entry / "memory.db"
            core_file = entry / "core_memory.md"
            if not is_self and not db_file.exists() and not core_file.exists():
                continue

            display_name = self.agent_name if is_self else self._read_agent_display_name(entry)
            w_cnt, a_cnt, last_act = 0, 0, ""
            if db_file.exists():
                try:
                    conn = self._connect() if is_self else self._connect_readonly(db_file)
                    try:
                        w_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'working'").fetchone()[0]
                        a_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'archive'").fetchone()[0]
                        last_act = conn.execute("SELECT MAX(last_accessed) FROM memories").fetchone()[0] or ""
                    finally:
                        conn.close()
                except Exception:
                    pass
            core_chars = len(core_file.read_text(encoding="utf-8").strip()) if core_file.exists() else 0
            agents.append(
                {
                    "agent_id": aid,
                    "display_name": display_name,
                    "is_self": is_self,
                    "access": "read_write" if is_self else "read_only",
                    "working_count": w_cnt,
                    "archive_count": a_cnt,
                    "core_chars": core_chars,
                    "last_activity": last_act,
                    "dir": str(entry),
                }
            )
        # 自身排在第一位，其余按最近活跃时间倒序
        agents.sort(key=lambda x: (not x["is_self"], x["last_activity"]), reverse=False)
        self_list = [a for a in agents if a["is_self"]]
        peer_list = sorted([a for a in agents if not a["is_self"]], key=lambda x: x["last_activity"], reverse=True)
        return self_list + peer_list

    def _read_peer_records(
        self,
        peer_dir: Path,
        layer: str | None = None,
        limit: int = 500,
    ) -> list[MemoryRecord]:
        db_file = peer_dir / "memory.db"
        if not db_file.exists():
            return []
        try:
            conn = self._connect_readonly(db_file)
            try:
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
            finally:
                conn.close()
        except Exception:
            return []

    def get_peer_records_for_recall(
        self,
        agent_id: str = "",
        include_archived: bool = True,
        limit_per_peer: int = 500,
    ) -> list[tuple[str, str, MemoryRecord]]:
        """供混合语义检索使用的跨 AI 只读记忆加载器。"""
        if not self.agents_dir or not self.agents_dir.exists():
            return []
        layer_filter = None if include_archived else "working"
        tagged: list[tuple[str, str, MemoryRecord]] = []

        if agent_id:
            target = self._validate_peer_dir(agent_id)
            if not target or target.name == self.agent_id:
                return []
            disp = self._read_agent_display_name(target)
            for rec in self._read_peer_records(target, layer=layer_filter, limit=limit_per_peer):
                tagged.append((target.name, disp, rec))
            return tagged

        for entry in sorted(self.agents_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir() or entry.name == self.agent_id:
                continue
            disp = self._read_agent_display_name(entry)
            for rec in self._read_peer_records(entry, layer=layer_filter, limit=limit_per_peer):
                tagged.append((entry.name, disp, rec))
        return tagged

    def get_peer_highlights(
        self,
        top_k: int = PEER_SESSION_TOP_K,
        now: datetime | None = None,
    ) -> list[dict]:
        """纯标准库快速提取其他 AI 伙伴近期最鲜活的若干条工作记忆（只读），用于开场知晓用户跨平台近况。"""
        if top_k <= 0 or not self.agents_dir or not self.agents_dir.exists():
            return []
        ref_now = now or now_utc()
        candidates: list[dict] = []
        for entry in sorted(self.agents_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir() or entry.name == self.agent_id:
                continue
            disp = self._read_agent_display_name(entry)
            for rec in self._read_peer_records(entry, layer="working", limit=200):
                is_anchor = rec.category.lower() in ANCHOR_CATEGORIES
                ret = calc_retention_score(
                    rec.last_accessed,
                    rec.importance,
                    rec.access_count,
                    now=ref_now,
                    base_days=BASE_STABILITY_DAYS,
                    imp_factor=IMPORTANCE_STABILITY_FACTOR,
                    acc_factor=ACCESS_STABILITY_FACTOR,
                    is_anchor=is_anchor,
                    anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
                    anchor_bonus=ANCHOR_RETENTION_BONUS,
                )
                if ret >= FORGET_THRESHOLD:
                    candidates.append(
                        {
                            "agent_id": entry.name,
                            "agent_name": disp,
                            "read_only": True,
                            "id": rec.id,
                            "category": rec.category,
                            "importance": rec.importance,
                            "retention": ret,
                            "last_accessed": rec.last_accessed,
                            "content": rec.content,
                        }
                    )
        candidates.sort(key=lambda x: (x["retention"], x["last_accessed"]), reverse=True)
        return candidates[:top_k]

    def read_peer_memories(
        self,
        agent_id: str = "",
        layer: str = "working",
        limit: int = 10,
        include_core: bool = False,
    ) -> dict:
        """只读串门工具：查看某个指定 AI 伙伴（或全部其他 AI 伙伴）的记忆近况与可选核心档案。"""
        if not self.agents_dir or not self.agents_dir.exists():
            return {
                "read_only": True,
                "note": "当前处于单目录隔离模式，未发现其他 AI 伙伴目录。",
                "peers": [],
                "items": [],
            }

        now = now_utc()
        layer_arg = None if layer == "all" else layer

        if agent_id:
            if agent_id == self.agent_id:
                return {"error": f"{agent_id} 是你自己，请使用 list_memories / read_core_memory 查看自身记忆。"}
            target = self._validate_peer_dir(agent_id)
            if not target:
                available = [a["agent_id"] for a in self.list_agents() if not a["is_self"]]
                return {"error": f"未找到其他 AI 伙伴 '{agent_id}'。可用伙伴：{available}"}
            disp = self._read_agent_display_name(target)
            fetch_limit = max(limit * 5, 200)
            recs = self._read_peer_records(target, layer=layer_arg, limit=fetch_limit)
            items = []
            for r in recs:
                is_anchor = r.category.lower() in ANCHOR_CATEGORIES
                ret = calc_retention_score(
                    r.last_accessed,
                    r.importance,
                    r.access_count,
                    now=now,
                    base_days=BASE_STABILITY_DAYS,
                    imp_factor=IMPORTANCE_STABILITY_FACTOR,
                    acc_factor=ACCESS_STABILITY_FACTOR,
                    is_anchor=is_anchor,
                    anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
                    anchor_bonus=ANCHOR_RETENTION_BONUS,
                )
                items.append(
                    {
                        "agent_id": target.name,
                        "agent_name": disp,
                        "read_only": True,
                        "id": r.id,
                        "layer": r.layer,
                        "category": r.category,
                        "importance": r.importance,
                        "retention": ret,
                        "tags": r.tags,
                        "last_accessed": r.last_accessed,
                        "content": r.content,
                    }
                )
            items.sort(key=lambda x: (x["retention"], x["last_accessed"]), reverse=True)
            items = items[:limit]
            res: dict = {
                "agent_id": target.name,
                "agent_name": disp,
                "read_only": True,
                "count": len(items),
                "items": items,
                "reminder": "以上内容来自其他 AI 伙伴的记忆本（只读参考），可用于了解用户近况，请勿冒充对方身份或照搬对方人设。",
            }
            if include_core:
                core_file = target / "core_memory.md"
                res["core_memory"] = (
                    core_file.read_text(encoding="utf-8").strip() if core_file.exists() else ""
                )
            return res

        # 未指定 agent_id：聚合全部其他 AI 伙伴的近期鲜活记忆
        peers = [a for a in self.list_agents() if not a["is_self"]]
        items = self.get_peer_highlights(top_k=limit, now=now)
        return {
            "read_only": True,
            "peer_count": len(peers),
            "peers": [
                {
                    "agent_id": p["agent_id"],
                    "display_name": p["display_name"],
                    "working_count": p["working_count"],
                    "last_activity": p["last_activity"],
                }
                for p in peers
            ],
            "count": len(items),
            "items": items,
            "reminder": "以上内容来自其他 AI 伙伴的记忆本（只读参考），可用于了解用户近况，请勿冒充对方身份或照搬对方人设。",
        }

    # --- 共享「成长镜像册（User Portrait）」管理 ---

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
        级联触发评估（防单次大改打爆，无死板日历锁）：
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

    def write_portrait(self, content: str, author: str = "", summary: str = "") -> dict:
        author_clean = author.strip() or (self.agent_name if self.agent_name != "default" else "")
        if not author_clean:
            raise ValueError("必须填写执笔 AI 署名（author），例如 'Gemini (Antigravity)' 或 'DeepSeek Harness'。")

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

        if "执笔 AI" not in body[:240]:
            full_doc = "\n".join(meta_lines) + "\n\n" + body + "\n"
        else:
            full_doc = body + "\n"

        self.portrait_path.parent.mkdir(parents=True, exist_ok=True)
        self.portraits_dir.mkdir(parents=True, exist_ok=True)
        self.portrait_path.write_text(full_doc, encoding="utf-8")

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
        peers = [a for a in self.list_agents() if not a["is_self"]]
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "our_live_home": str(OUR_LIVE_HOME),
            "data_dir": str(self.db_path.parent),
            "portrait_path": str(self.portrait_path),
            "core_memory_chars": core_chars,
            "core_memory_soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "core_over_soft_limit": (
                CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and core_chars > CORE_MEMORY_SOFT_LIMIT_CHARS
            ),
            "working_count": w_cnt,
            "archive_count": a_cnt,
            "categories": cats,
            "peers": peers,
            "sleep_status": sleep_status,
            "portrait_status": portrait_status,
        }
