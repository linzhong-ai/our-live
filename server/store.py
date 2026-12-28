"""our-live 核心 SQLite 记忆存储层与高水位睡眠状态机（v1.4.0 · 模块化精简版）。"""

from __future__ import annotations

import difflib
import json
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
    PORTRAIT_MIN_CORE_CHANGE_RATIO,
    PORTRAIT_PATH,
    PORTRAITS_DIR,
    PROMOTE_MIN_ACCESS,
    PROMOTE_MIN_IMPORTANCE,
    SELF_NOTE_PATH,
    SELF_NOTES_DIR,
    SLEEP_PROMOTE_THRESHOLD,
    SLEEP_WORKING_HIGH_WATERMARK,
    SLEEP_WRITES_THRESHOLD,
    sanitize_agent_id,
)
from decay import calc_retention_score, now_iso, now_utc
from journals import PortraitJournal, SelfNoteJournal
from peers import PeerReader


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
    SQLite (WAL) 核心记忆存储与睡眠状态机（纯标准库，供 Hook 与 MCP Server 共用）。
    通过组合模式委托：
    - self.peers    (PeerReader)      : 跨 AI 严格只读串门（mode=ro + query_only）
    - self.portrait (PortraitJournal) : 共享成长镜像册 + 全局 portrait_meta.json 同步
    - self.self_note(SelfNoteJournal) : 当前 AI 专属自主「自我认知与关系手记」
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

        p_path = Path(portrait_path) if portrait_path is not None else (base_dir / "portrait.md" if custom_paths else Path(PORTRAIT_PATH))
        p_dir = Path(portraits_dir) if portraits_dir is not None else (base_dir / "portraits" if custom_paths else Path(PORTRAITS_DIR))
        s_path = (base_dir / "self_note.md") if custom_paths else Path(SELF_NOTE_PATH)
        s_dir = (base_dir / "self_notes") if custom_paths else Path(SELF_NOTES_DIR)

        self.portrait_path = p_path
        self.portraits_dir = p_dir
        self.self_note_path = s_path
        self.self_notes_dir = s_dir

        self.agent_id = sanitize_agent_id(agent_id) if agent_id is not None else AGENT_ID
        self.agent_name = (agent_name.strip() if agent_name else "") or (
            self.agent_id if agent_id is not None else AGENT_NAME
        )
        self.agents_dir: Path | None = (
            (None if custom_paths else AGENTS_DIR)
            if agents_dir is ...
            else (Path(agents_dir) if agents_dir is not None else None)
        )
        self.agent_meta_path = base_dir / "agent.json"

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()
        if self.agents_dir is not None:
            self._write_agent_meta()

        # 组合子模块：职责单一，边界清晰
        self.peers = PeerReader(self)
        self.portrait = PortraitJournal(self, p_path, p_dir)
        self.self_note = SelfNoteJournal(self, s_path, s_dir)

    def _write_agent_meta(self) -> None:
        try:
            existing = json.loads(self.agent_meta_path.read_text(encoding="utf-8")) if self.agent_meta_path.exists() else {}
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
                    json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
        except Exception:
            pass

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
            conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_layer ON memories(layer);")
            cols = {row["name"] for row in conn.execute("PRAGMA table_info(memories)").fetchall()}
            if "reviewed_at" not in cols:
                conn.execute("ALTER TABLE memories ADD COLUMN reviewed_at TEXT NOT NULL DEFAULT '';")

            conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);")
            conn.executemany(
                "INSERT OR IGNORE INTO meta (key, value) VALUES (?, ?);",
                [
                    ("writes_since_sleep", "0"),
                    ("last_sleep_at", ""),
                    ("effective_core_updates_since_portrait", "0"),
                    ("anchors_since_portrait", "0"),
                    ("last_portrait_at", ""),
                    ("last_portrait_author", ""),
                    ("anchors_since_self_note", "0"),
                    ("portrait_updates_since_self_note", "0"),
                    ("last_self_note_at", ""),
                ],
            )

    def _get_meta(self, conn: sqlite3.Connection, key: str, default: str = "") -> str:
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def _set_meta(self, conn: sqlite3.Connection, key: str, value: str) -> None:
        conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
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

    # --- 核心 CRUD ---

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
                self._set_meta(conn, "writes_since_sleep", str(int(self._get_meta(conn, "writes_since_sleep", "0") or 0) + 1))
                if cat.lower() in ANCHOR_CATEGORIES:
                    self._set_meta(conn, "anchors_since_portrait", str(int(self._get_meta(conn, "anchors_since_portrait", "0") or 0) + 1))
                    self._set_meta(conn, "anchors_since_self_note", str(int(self._get_meta(conn, "anchors_since_self_note", "0") or 0) + 1))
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
                rows = conn.execute("SELECT * FROM memories ORDER BY last_accessed DESC LIMIT ?", (limit,)).fetchall()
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
            return conn.execute("UPDATE memories SET layer = 'archive' WHERE id = ?", (memory_id,)).rowcount > 0

    def delete_memory(self, memory_id: int) -> bool:
        with self._connect() as conn:
            return conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,)).rowcount > 0

    # --- 零消耗懒归档与高水位睡眠状态机 ---

    def auto_prune_decayed(self, now: datetime | None = None) -> list[dict]:
        ref_now = now or now_utc()
        pruned: list[dict] = []
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, content, category, importance, access_count, last_accessed FROM memories WHERE layer = 'working'"
            ).fetchall()
            to_archive: list[int] = []
            for r in rows:
                ret = calc_retention_score(
                    r["last_accessed"],
                    r["importance"],
                    r["access_count"],
                    now=ref_now,
                    base_days=BASE_STABILITY_DAYS,
                    imp_factor=IMPORTANCE_STABILITY_FACTOR,
                    acc_factor=ACCESS_STABILITY_FACTOR,
                    is_anchor=str(r["category"]).lower() in ANCHOR_CATEGORIES,
                    anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
                    anchor_bonus=ANCHOR_RETENTION_BONUS,
                )
                if ret < FORGET_THRESHOLD:
                    to_archive.append(int(r["id"]))
                    pruned.append({"id": int(r["id"]), "category": r["category"], "retention": ret, "content": r["content"]})
            if to_archive:
                conn.executemany("UPDATE memories SET layer = 'archive' WHERE id = ?", [(mid,) for mid in to_archive])
        return pruned

    def get_sleep_status(self, now: datetime | None = None, auto_prune: bool = False) -> dict:
        ref_now = now or now_utc()
        auto_archived = self.auto_prune_decayed(now=ref_now) if auto_prune else []
        with self._connect() as conn:
            writes_since_sleep = int(self._get_meta(conn, "writes_since_sleep", "0") or 0)
            last_sleep_at = self._get_meta(conn, "last_sleep_at", "")
            working_rows = conn.execute(
                "SELECT id, category, importance, access_count, reviewed_at FROM memories WHERE layer = 'working'"
            ).fetchall()

        working_count = len(working_rows)
        unreviewed_promote = sum(
            1
            for r in working_rows
            if not r["reviewed_at"]
            and (
                r["importance"] >= PROMOTE_MIN_IMPORTANCE
                or r["access_count"] >= PROMOTE_MIN_ACCESS
                or str(r["category"]).lower() in ANCHOR_CATEGORIES
            )
        )
        reasons: list[str] = []
        if writes_since_sleep >= SLEEP_WRITES_THRESHOLD:
            reasons.append(f"自上次整理后新增 {writes_since_sleep} 条记忆（阈值 {SLEEP_WRITES_THRESHOLD}）")
        if unreviewed_promote >= SLEEP_PROMOTE_THRESHOLD:
            reasons.append(f"有 {unreviewed_promote} 条待晋升的高价值记忆（阈值 {SLEEP_PROMOTE_THRESHOLD}）")
        if working_count >= SLEEP_WORKING_HIGH_WATERMARK and writes_since_sleep >= 2:
            reasons.append(f"海马体活跃条目达 {working_count} 条高水位（阈值 {SLEEP_WORKING_HIGH_WATERMARK}）")

        return {
            "sleep_due": len(reasons) > 0,
            "reasons": reasons,
            "working_count": working_count,
            "writes_since_sleep": writes_since_sleep,
            "unreviewed_promote_count": unreviewed_promote,
            "last_sleep_at": last_sleep_at,
            "auto_archived_count": len(auto_archived),
            "thresholds": {
                "writes": SLEEP_WRITES_THRESHOLD,
                "promote": SLEEP_PROMOTE_THRESHOLD,
                "working_high_watermark": SLEEP_WORKING_HIGH_WATERMARK,
            },
        }

    def mark_sleep_completed(self) -> str:
        ts = now_iso()
        with self._connect() as conn:
            self._set_meta(conn, "last_sleep_at", ts)
            self._set_meta(conn, "writes_since_sleep", "0")
            conn.execute("UPDATE memories SET reviewed_at = ? WHERE layer = 'working'", (ts,))
        return ts

    # --- 核心皮层读写（防单次大改打爆） ---

    def read_core_memory(self) -> str:
        return self.core_path.read_text(encoding="utf-8").strip() if self.core_path.exists() else ""

    def write_core_memory(self, new_content: str) -> dict:
        old_text = self.read_core_memory()
        self.core_path.parent.mkdir(parents=True, exist_ok=True)
        new_clean = new_content.strip()
        self.core_path.write_text(new_clean + "\n", encoding="utf-8")
        char_count = len(new_clean)
        over_limit = CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and char_count > CORE_MEMORY_SOFT_LIMIT_CHARS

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
            "portrait_status": self.portrait.get_status(),
        }

    # --- 向后兼容的简洁委托门面 ---

    def list_agents(self) -> list[dict]:
        return self.peers.list_agents()

    def get_peer_records_for_recall(self, agent_id: str = "", include_archived: bool = True, limit_per_peer: int = 500):
        return self.peers.get_records_for_recall(agent_id=agent_id, include_archived=include_archived, limit_per_peer=limit_per_peer)

    def get_peer_highlights(self, top_k: int = PEER_SESSION_TOP_K, now: datetime | None = None) -> list[dict]:
        return self.peers.get_highlights(top_k=top_k, now=now)

    def read_peer_memories(self, agent_id: str = "", layer: str = "working", limit: int = 10, include_core: bool = False) -> dict:
        return self.peers.read_peer_memories(agent_id=agent_id, layer=layer, limit=limit, include_core=include_core)

    def get_portrait_status(self) -> dict:
        return self.portrait.get_status()

    def read_portrait(self, include_history: bool = False, snapshot_filename: str = "") -> dict:
        return self.portrait.read(include_history=include_history, snapshot_filename=snapshot_filename)

    def write_portrait(self, content: str, author: str = "", summary: str = "") -> dict:
        return self.portrait.write(content=content, author=author, summary=summary)

    def get_self_reflection_status(self) -> dict:
        return self.self_note.get_status()

    def read_self_note_text(self) -> str:
        return self.self_note.read_text()

    def read_self_note(self, include_history: bool = False, snapshot_filename: str = "") -> dict:
        return self.self_note.read(include_history=include_history, snapshot_filename=snapshot_filename)

    def write_self_note(self, content: str = "", summary: str = "", keep_unchanged: bool = False) -> dict:
        return self.self_note.write(content=content, summary=summary, keep_unchanged=keep_unchanged)

    def get_stats(self, auto_prune: bool = False) -> dict:
        sleep_status = self.get_sleep_status(auto_prune=auto_prune)
        with self._connect() as conn:
            w_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'working'").fetchone()[0]
            a_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'archive'").fetchone()[0]
            cats = [r[0] for r in conn.execute("SELECT DISTINCT category FROM memories ORDER BY category").fetchall()]
        core_chars = len(self.read_core_memory())
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "our_live_home": str(OUR_LIVE_HOME),
            "data_dir": str(self.db_path.parent),
            "portrait_path": str(self.portrait_path),
            "self_note_path": str(self.self_note_path),
            "self_note_chars": len(self.read_self_note_text()),
            "core_memory_chars": core_chars,
            "core_memory_soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "core_over_soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and core_chars > CORE_MEMORY_SOFT_LIMIT_CHARS,
            "working_count": w_cnt,
            "archive_count": a_cnt,
            "categories": cats,
            "peers": [a for a in self.list_agents() if not a["is_self"]],
            "sleep_status": sleep_status,
            "portrait_status": self.portrait.get_status(),
            "self_reflection_status": self.self_note.get_status(),
        }
