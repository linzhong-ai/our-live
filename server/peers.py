"""our-live 跨 AI 只读串门模块（PeerReader）：严格采用 SQLite mode=ro + query_only 物理只读锁。"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from config import (
    ACCESS_STABILITY_FACTOR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    PEER_SESSION_TOP_K,
)
from decay import calc_retention_score, now_utc

if TYPE_CHECKING:
    from store import MemoryRecord, MemoryStore


def connect_readonly(peer_db: Path) -> sqlite3.Connection:
    """严格以 SQLite 只读 URI + query_only 模式打开其他 AI 的数据库，物理杜绝误写。"""
    uri = f"file:{peer_db.resolve().as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=3.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON;")
    conn.execute("PRAGMA busy_timeout=3000;")
    return conn


class PeerReader:
    """负责发现共享根目录下的所有 AI 伙伴，并以严格只读方式读取其工作记忆与可选核心档案（绝不读取对方 self_note.md）。"""

    def __init__(self, store: MemoryStore) -> None:
        self.store = store

    @staticmethod
    def read_display_name(agent_dir: Path) -> str:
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

    def validate_peer_dir(self, agent_id: str) -> Path | None:
        agents_dir = self.store.agents_dir
        if not agents_dir or not agents_dir.exists():
            return None
        safe_id = Path(agent_id).name
        if not safe_id or safe_id != agent_id or safe_id in (".", ".."):
            return None
        target = agents_dir / safe_id
        if not target.is_dir():
            return None
        try:
            target.resolve().relative_to(agents_dir.resolve())
        except ValueError:
            return None
        return target

    def list_agents(self) -> list[dict]:
        """列出共享根目录下全部 AI 伙伴的记忆本概况（自身 read_write，伙伴 read_only）。"""
        agents_dir = self.store.agents_dir
        if not agents_dir or not agents_dir.exists():
            with self.store._connect() as conn:
                w_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'working'").fetchone()[0]
                a_cnt = conn.execute("SELECT COUNT(*) FROM memories WHERE layer = 'archive'").fetchone()[0]
                last_act = conn.execute("SELECT MAX(last_accessed) FROM memories").fetchone()[0] or ""
            return [
                {
                    "agent_id": self.store.agent_id,
                    "display_name": self.store.agent_name,
                    "is_self": True,
                    "access": "read_write",
                    "working_count": w_cnt,
                    "archive_count": a_cnt,
                    "core_chars": len(self.store.read_core_memory()),
                    "last_activity": last_act,
                    "dir": str(self.store.db_path.parent),
                }
            ]

        agents: list[dict] = []
        for entry in sorted(agents_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir():
                continue
            aid = entry.name
            is_self = aid == self.store.agent_id
            db_file = entry / "memory.db"
            core_file = entry / "core_memory.md"
            if not is_self and not db_file.exists() and not core_file.exists():
                continue

            display_name = self.store.agent_name if is_self else self.read_display_name(entry)
            w_cnt, a_cnt, last_act = 0, 0, ""
            if db_file.exists():
                try:
                    conn = self.store._connect() if is_self else connect_readonly(db_file)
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

        self_list = [a for a in agents if a["is_self"]]
        peer_list = sorted([a for a in agents if not a["is_self"]], key=lambda x: x["last_activity"], reverse=True)
        return self_list + peer_list

    def read_peer_records(
        self,
        peer_dir: Path,
        layer: str | None = None,
        limit: int = 500,
    ) -> list[MemoryRecord]:
        db_file = peer_dir / "memory.db"
        if not db_file.exists():
            return []
        try:
            conn = connect_readonly(db_file)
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
                return [self.store._row_to_record(r) for r in rows]
            finally:
                conn.close()
        except Exception:
            return []

    def get_records_for_recall(
        self,
        agent_id: str = "",
        include_archived: bool = True,
        limit_per_peer: int = 500,
    ) -> list[tuple[str, str, MemoryRecord]]:
        agents_dir = self.store.agents_dir
        if not agents_dir or not agents_dir.exists():
            return []
        layer_filter = None if include_archived else "working"
        tagged: list[tuple[str, str, MemoryRecord]] = []

        if agent_id:
            target = self.validate_peer_dir(agent_id)
            if not target or target.name == self.store.agent_id:
                return []
            disp = self.read_display_name(target)
            for rec in self.read_peer_records(target, layer=layer_filter, limit=limit_per_peer):
                tagged.append((target.name, disp, rec))
            return tagged

        for entry in sorted(agents_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir() or entry.name == self.store.agent_id:
                continue
            disp = self.read_display_name(entry)
            for rec in self.read_peer_records(entry, layer=layer_filter, limit=limit_per_peer):
                tagged.append((entry.name, disp, rec))
        return tagged

    def _calc_retention(self, rec: MemoryRecord, now: datetime) -> float:
        is_anchor = rec.category.lower() in ANCHOR_CATEGORIES
        return calc_retention_score(
            rec.last_accessed,
            rec.importance,
            rec.access_count,
            now=now,
            base_days=BASE_STABILITY_DAYS,
            imp_factor=IMPORTANCE_STABILITY_FACTOR,
            acc_factor=ACCESS_STABILITY_FACTOR,
            is_anchor=is_anchor,
            anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
            anchor_bonus=ANCHOR_RETENTION_BONUS,
        )

    def get_highlights(
        self,
        top_k: int = PEER_SESSION_TOP_K,
        now: datetime | None = None,
    ) -> list[dict]:
        """纯标准库快速提取其他 AI 伙伴近期最鲜活的工作记忆（只读），用于开场知晓跨平台近况。"""
        agents_dir = self.store.agents_dir
        if top_k <= 0 or not agents_dir or not agents_dir.exists():
            return []
        ref_now = now or now_utc()
        candidates: list[dict] = []
        for entry in sorted(agents_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_dir() or entry.name == self.store.agent_id:
                continue
            disp = self.read_display_name(entry)
            for rec in self.read_peer_records(entry, layer="working", limit=200):
                ret = self._calc_retention(rec, ref_now)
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
        """只读串门查看指定 AI 伙伴（或聚合全部伙伴）的记忆近况与可选 core_memory.md（绝不读取对方 self_note.md）。"""
        agents_dir = self.store.agents_dir
        if not agents_dir or not agents_dir.exists():
            return {
                "read_only": True,
                "note": "当前处于单目录隔离模式，未发现其他 AI 伙伴目录。",
                "peers": [],
                "items": [],
            }

        now = now_utc()
        layer_arg = None if layer == "all" else layer

        if agent_id:
            if agent_id == self.store.agent_id:
                return {"error": f"{agent_id} 是你自己，请使用 list_memories / read_core_memory 查看自身记忆。"}
            target = self.validate_peer_dir(agent_id)
            if not target:
                available = [a["agent_id"] for a in self.list_agents() if not a["is_self"]]
                return {"error": f"未找到其他 AI 伙伴 '{agent_id}'。可用伙伴：{available}"}
            disp = self.read_display_name(target)
            fetch_limit = max(limit * 5, 200)
            recs = self.read_peer_records(target, layer=layer_arg, limit=fetch_limit)
            items = [
                {
                    "agent_id": target.name,
                    "agent_name": disp,
                    "read_only": True,
                    "id": r.id,
                    "layer": r.layer,
                    "category": r.category,
                    "importance": r.importance,
                    "retention": self._calc_retention(r, now),
                    "tags": r.tags,
                    "last_accessed": r.last_accessed,
                    "content": r.content,
                }
                for r in recs
            ]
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

        peers = [a for a in self.list_agents() if not a["is_self"]]
        items = self.get_highlights(top_k=limit, now=now)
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
