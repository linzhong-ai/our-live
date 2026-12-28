"""
our-live 不可变快照 Markdown 手记统一引擎（v1.4.0）：
- SnapshotJournal：复用不可变快照归档、历史清单、路径穿越校验逻辑；
- PortraitJournal：共享成长镜像册（portrait.md + portraits/ + 全局同步元数据 portrait_meta.json）；
- SelfNoteJournal：当前 AI 专属自主「自我认知与关系手记」（self_note.md + self_notes/）。
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from config import (
    PORTRAIT_ANCHORS_THRESHOLD,
    PORTRAIT_CORE_UPDATES_THRESHOLD,
    PORTRAIT_MIN_CORE_CHANGE_RATIO,
    SELF_NOTE_SOFT_LIMIT_CHARS,
    SELF_REFLECTION_ANCHORS_THRESHOLD,
)
from decay import now_iso

if TYPE_CHECKING:
    from store import MemoryStore


def safe_slug(raw: str, max_len: int = 40, fallback: str = "AI") -> str:
    cleaned = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "-", (raw or "").strip()).strip("-._")
    return cleaned[:max_len] or fallback


class SnapshotJournal:
    """通用的「当前页 Markdown + 不可变时间戳归档目录」基础引擎，统一路径安全与快照管理。"""

    def __init__(self, current_path: Path, archive_dir: Path, header_keys: tuple[str, ...]) -> None:
        self.current_path = Path(current_path)
        self.archive_dir = Path(archive_dir)
        self.header_keys = header_keys

    def read_text(self) -> str:
        if not self.current_path.exists():
            return ""
        return self.current_path.read_text(encoding="utf-8").strip()

    def list_snapshots(self) -> list[dict]:
        if not self.archive_dir.exists():
            return []
        files = sorted(self.archive_dir.glob("*.md"), key=lambda p: p.name, reverse=True)
        out: list[dict] = []
        for f in files:
            hint = ""
            try:
                for ln in f.read_text(encoding="utf-8").splitlines()[:6]:
                    if any(k in ln for k in self.header_keys):
                        hint = ln.strip("- *> ")
                        break
            except Exception:
                pass
            out.append({"filename": f.name, "size_bytes": f.stat().st_size, "header_hint": hint})
        return out

    def read_snapshot(self, filename: str, dir_label: str) -> dict:
        safe_name = Path(filename).name
        if safe_name != filename or not safe_name.endswith(".md"):
            return {"error": f"非法快照文件名，仅允许读取 {dir_label}/ 目录下的 .md 文件。"}
        target = self.archive_dir / safe_name
        if not target.exists():
            return {"error": f"未找到快照文件：{safe_name}"}
        try:
            target.resolve().relative_to(self.archive_dir.resolve())
        except ValueError:
            return {"error": f"非法路径访问：{filename}"}
        text = target.read_text(encoding="utf-8").strip()
        return {"filename": safe_name, "path": str(target), "chars": len(text), "content": text}

    def save_with_snapshot(self, full_doc: str, stem_suffix: str = "") -> tuple[str, Path]:
        self.current_path.parent.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        self.current_path.write_text(full_doc, encoding="utf-8")

        file_stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        base_name = f"{file_stamp}_{stem_suffix}" if stem_suffix else file_stamp
        snap_name = f"{base_name}.md"
        snap_path = self.archive_dir / snap_name
        seq = 2
        while snap_path.exists():
            snap_name = f"{base_name}_{seq}.md"
            snap_path = self.archive_dir / snap_name
            seq += 1
        snap_path.write_text(full_doc, encoding="utf-8")
        return snap_name, snap_path


class PortraitJournal:
    """
    多 AI 共享「成长镜像册（User Portrait）」管理器：
    - 写入 ~/.our-live/portrait.md 与 ~/.our-live/portraits/ 不可变快照；
    - 同步维护全局共享元数据 ~/.our-live/portrait_meta.json，彻底消除多 AI 之间最新执笔人/时间状态分叉。
    """

    def __init__(self, store: MemoryStore, portrait_path: Path, portraits_dir: Path) -> None:
        self.store = store
        self.journal = SnapshotJournal(portrait_path, portraits_dir, header_keys=("执笔", "Author"))
        self.meta_path = portrait_path.parent / "portrait_meta.json"

    def _read_shared_meta(self) -> dict:
        if self.meta_path.exists():
            try:
                data = json.loads(self.meta_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        # 若尚未生成 portrait_meta.json，则从 portraits/ 最新快照文件头实时解析，保证跨 AI 状态一致
        snaps = self.journal.list_snapshots()
        if snaps:
            latest = snaps[0]
            author = ""
            hint = latest.get("header_hint", "")
            if "：" in hint:
                author = hint.split("：", 1)[1].strip("* ")
            elif ":" in hint:
                author = hint.split(":", 1)[1].strip("* ")
            return {
                "last_portrait_at": latest["filename"][:15],
                "last_portrait_author": author,
                "latest_snapshot": latest["filename"],
            }
        return {}

    def _write_shared_meta(self, ts_iso: str, author: str, snap_name: str, summary: str) -> None:
        payload = {
            "last_portrait_at": ts_iso,
            "last_portrait_author": author,
            "latest_snapshot": snap_name,
            "summary": summary.strip(),
        }
        try:
            self.meta_path.parent.mkdir(parents=True, exist_ok=True)
            self.meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass

    def get_status(self) -> dict:
        with self.store._connect() as conn:
            eff_updates = int(self.store._get_meta(conn, "effective_core_updates_since_portrait", "0") or 0)
            anchors = int(self.store._get_meta(conn, "anchors_since_portrait", "0") or 0)
            local_at = self.store._get_meta(conn, "last_portrait_at", "")
            local_author = self.store._get_meta(conn, "last_portrait_author", "")

        shared = self._read_shared_meta()
        last_at = shared.get("last_portrait_at") or local_at
        last_author = shared.get("last_portrait_author") or local_author

        reasons: list[str] = []
        if eff_updates >= PORTRAIT_CORE_UPDATES_THRESHOLD:
            reasons.append(
                f"深层核心记忆已累计经历 {eff_updates} 轮实质更新（阈值 {PORTRAIT_CORE_UPDATES_THRESHOLD} 轮）"
            )
        if anchors >= PORTRAIT_ANCHORS_THRESHOLD and eff_updates >= 1:
            reasons.append(
                f"已沉淀 {anchors} 条新情感锚点且经过 {eff_updates} 轮深层更新（阈值 {PORTRAIT_ANCHORS_THRESHOLD} 条）"
            )

        snaps = self.journal.list_snapshots()
        return {
            "portrait_due": len(reasons) > 0,
            "reasons": reasons,
            "has_portrait": self.journal.current_path.exists(),
            "effective_core_updates": eff_updates,
            "anchors_since_portrait": anchors,
            "last_portrait_at": last_at,
            "last_portrait_author": last_author,
            "latest_snapshot": shared.get("latest_snapshot") or (snaps[0]["filename"] if snaps else ""),
            "snapshot_count": len(snaps),
            "thresholds": {
                "effective_core_updates": PORTRAIT_CORE_UPDATES_THRESHOLD,
                "anchors_with_core_update": PORTRAIT_ANCHORS_THRESHOLD,
                "min_core_change_ratio": PORTRAIT_MIN_CORE_CHANGE_RATIO,
            },
        }

    def read(self, include_history: bool = False, snapshot_filename: str = "") -> dict:
        if snapshot_filename.strip():
            return self.journal.read_snapshot(snapshot_filename.strip(), "portraits")
        text = self.journal.read_text()
        res: dict = {
            "path": str(self.journal.current_path),
            "exists": bool(text),
            "chars": len(text),
            "content": text,
            "portrait_status": self.get_status(),
        }
        if include_history:
            res["snapshots"] = self.journal.list_snapshots()
        return res

    def write(self, content: str, author: str = "", summary: str = "") -> dict:
        author_clean = author.strip() or (self.store.agent_name if self.store.agent_name != "default" else "")
        if not author_clean:
            raise ValueError("必须填写执笔 AI 署名（author），例如 'Gemini (Antigravity)' 或 'DeepSeek Harness'。")

        body = content.strip()
        if not body:
            raise ValueError("成长镜像册正文 content 不能为空。")
        ts_iso = now_iso()
        local_date = datetime.now().strftime("%Y-%m-%d %H:%M")

        meta_lines = [
            f"> **执笔 AI / 平台**：{author_clean}",
            f"> **侧写时间**：{local_date}",
        ]
        if summary.strip():
            meta_lines.append(f"> **本页变化摘要**：{summary.strip()}")
        meta_lines.append(
            "> **流动声明**：本页仅代表执笔 AI 截至此刻基于真实记忆所看见的你，绝非固定标签，欢迎随时推翻或由不同 AI 续写新视角。"
        )
        full_doc = ("\n".join(meta_lines) + "\n\n" + body + "\n") if "执笔 AI" not in body[:240] else (body + "\n")

        snap_name, snap_path = self.journal.save_with_snapshot(full_doc, stem_suffix=safe_slug(author_clean))
        self._write_shared_meta(ts_iso, author_clean, snap_name, summary)

        with self.store._connect() as conn:
            self.store._set_meta(conn, "effective_core_updates_since_portrait", "0")
            self.store._set_meta(conn, "anchors_since_portrait", "0")
            self.store._set_meta(conn, "last_portrait_at", ts_iso)
            self.store._set_meta(conn, "last_portrait_author", author_clean)
            prev_pu = int(self.store._get_meta(conn, "portrait_updates_since_self_note", "0") or 0)
            self.store._set_meta(conn, "portrait_updates_since_self_note", str(prev_pu + 1))

        return {
            "action": "portrait_updated",
            "author": author_clean,
            "path": str(self.journal.current_path),
            "snapshot_file": snap_name,
            "snapshot_path": str(snap_path),
            "chars": len(full_doc.strip()),
            "portrait_status": self.get_status(),
        }


class SelfNoteJournal:
    """当前 AI 专属自主维护的「自我认知与关系手记（self_note.md + self_notes/）」管理器。"""

    def __init__(self, store: MemoryStore, self_note_path: Path, self_notes_dir: Path) -> None:
        self.store = store
        self.journal = SnapshotJournal(self_note_path, self_notes_dir, header_keys=("变化摘要", "Summary"))

    def read_text(self) -> str:
        return self.journal.read_text()

    def get_status(self) -> dict:
        with self.store._connect() as conn:
            anchors = int(self.store._get_meta(conn, "anchors_since_self_note", "0") or 0)
            p_updates = int(self.store._get_meta(conn, "portrait_updates_since_self_note", "0") or 0)
            last_at = self.store._get_meta(conn, "last_self_note_at", "")

        reasons: list[str] = []
        if anchors >= SELF_REFLECTION_ANCHORS_THRESHOLD:
            reasons.append(f"已新沉淀 {anchors} 条情感锚点（阈值 {SELF_REFLECTION_ANCHORS_THRESHOLD} 条）")
        if p_updates >= 1:
            reasons.append(f"自上次自省后经历过 {p_updates} 次成长镜像册演进")

        snaps = self.journal.list_snapshots()
        return {
            "self_reflection_due": len(reasons) > 0,
            "reasons": reasons,
            "has_self_note": self.journal.current_path.exists(),
            "anchors_since_self_note": anchors,
            "portrait_updates_since_self_note": p_updates,
            "last_self_note_at": last_at,
            "snapshot_count": len(snaps),
            "soft_limit": SELF_NOTE_SOFT_LIMIT_CHARS,
            "thresholds": {"anchors": SELF_REFLECTION_ANCHORS_THRESHOLD, "portrait_updates": 1},
        }

    def read(self, include_history: bool = False, snapshot_filename: str = "") -> dict:
        if snapshot_filename.strip():
            snap = self.journal.read_snapshot(snapshot_filename.strip(), "self_notes")
            if "error" not in snap:
                snap["agent_id"] = self.store.agent_id
                snap["agent_name"] = self.store.agent_name
            return snap

        text = self.journal.read_text()
        chars = len(text)
        res: dict = {
            "agent_id": self.store.agent_id,
            "agent_name": self.store.agent_name,
            "path": str(self.journal.current_path),
            "exists": bool(text),
            "chars": chars,
            "soft_limit": SELF_NOTE_SOFT_LIMIT_CHARS,
            "over_soft_limit": SELF_NOTE_SOFT_LIMIT_CHARS > 0 and chars > SELF_NOTE_SOFT_LIMIT_CHARS,
            "content": text,
            "self_reflection_status": self.get_status(),
        }
        if include_history:
            res["snapshots"] = self.journal.list_snapshots()
        return res

    def write(self, content: str = "", summary: str = "", keep_unchanged: bool = False) -> dict:
        ts_iso = now_iso()
        if keep_unchanged:
            with self.store._connect() as conn:
                self.store._set_meta(conn, "anchors_since_self_note", "0")
                self.store._set_meta(conn, "portrait_updates_since_self_note", "0")
                self.store._set_meta(conn, "last_self_note_at", ts_iso)
            return {
                "action": "self_note_kept_unchanged",
                "agent_id": self.store.agent_id,
                "agent_name": self.store.agent_name,
                "path": str(self.journal.current_path),
                "self_reflection_status": self.get_status(),
            }

        body = content.strip()
        if not body:
            raise ValueError("写入自我手记时 content 不能为空；若确认无需更新请传 keep_unchanged=True。")

        local_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        meta_lines = [
            f"> **执笔 AI**：{self.store.agent_name}（`{self.store.agent_id}`）",
            f"> **自省时间**：{local_date}",
        ]
        if summary.strip():
            meta_lines.append(f"> **变化摘要**：{summary.strip()}")
        meta_lines.append(
            "> **流动声明**：本页由当前 AI 基于真实共同经历自主执笔，记录自我定位与关系距离，非外部脚本，随真实相处自然演化，对用户完全透明。"
        )
        full_doc = ("\n".join(meta_lines) + "\n\n" + body + "\n") if "执笔 AI" not in body[:200] else (body + "\n")

        snap_name, snap_path = self.journal.save_with_snapshot(full_doc)
        with self.store._connect() as conn:
            self.store._set_meta(conn, "anchors_since_self_note", "0")
            self.store._set_meta(conn, "portrait_updates_since_self_note", "0")
            self.store._set_meta(conn, "last_self_note_at", ts_iso)

        body_chars = len(body)
        return {
            "action": "self_note_updated",
            "agent_id": self.store.agent_id,
            "agent_name": self.store.agent_name,
            "path": str(self.journal.current_path),
            "snapshot_file": snap_name,
            "snapshot_path": str(snap_path),
            "body_chars": body_chars,
            "over_soft_limit": SELF_NOTE_SOFT_LIMIT_CHARS > 0 and body_chars > SELF_NOTE_SOFT_LIMIT_CHARS,
            "self_reflection_status": self.get_status(),
        }
