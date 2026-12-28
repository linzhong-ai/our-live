"""
our-live 常驻本地记忆 MCP Server（v1.4.0 · 15 个高内聚零冗余工具）。
统一共享根目录（~/.our-live/）：各 AI 独立日记本自写 + 跨 AI 物理只读串门 + 共享成长镜像册 + 自主自我与关系手记。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

try:
    from mcp.server.mcpserver import MCPServer  # mcp >= 2.x
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer  # mcp 1.x fallback

from config import (  # noqa: E402
    ACCESS_STABILITY_FACTOR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    CORE_MEMORY_SOFT_LIMIT_CHARS,
    DUPLICATE_SIM_THRESHOLD,
    FORGET_THRESHOLD,
    IMPORTANCE_STABILITY_FACTOR,
    PEER_SESSION_TOP_K,
    PROMOTE_MIN_ACCESS,
    PROMOTE_MIN_IMPORTANCE,
)
from decay import calc_retention_score, now_utc  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from scoring import rank_multi_agent_memories  # noqa: E402
from store import MemoryStore  # noqa: E402

mcp = MCPServer("our-live-memory")
store = MemoryStore()
embedder = LocalEmbedder()


def _json_resp(data: dict | list) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


@mcp.tool()
def remember(content: str, importance: int = 3, tags: str = "", category: str = "general") -> str:
    """将新记忆写入【当前 AI 自己】的海马体（自动本地 ONNX 向量去重），category='anchor' 享 1.6× 抗遗忘加成。"""
    emb_bytes = embedder.embed_document(f"{content} {tags}")
    new_vec = LocalEmbedder.bytes_to_vec(emb_bytes)

    for rec in store.list_memories(limit=500):
        old_vec = LocalEmbedder.bytes_to_vec(rec.embedding)
        if old_vec is not None and new_vec is not None:
            sim = LocalEmbedder.cosine_similarity(new_vec, old_vec)
            if sim >= DUPLICATE_SIM_THRESHOLD:
                updated = store.update_memory(
                    rec.id,
                    content=content,
                    embedding=emb_bytes,
                    importance=max(rec.importance, importance),
                    tags=tags or rec.tags,
                    category=category or rec.category,
                    layer="working",
                )
                store.touch_memory(rec.id)
                return _json_resp(
                    {
                        "action": "merged_existing",
                        "agent_id": store.agent_id,
                        "agent_name": store.agent_name,
                        "similarity": round(sim, 4),
                        "memory_id": updated.id if updated else rec.id,
                        "content": content,
                        "sleep_status": store.get_sleep_status(auto_prune=False),
                    }
                )

    rec = store.add_memory(content=content, embedding=emb_bytes, importance=importance, tags=tags, category=category)
    return _json_resp(
        {
            "action": "created",
            "agent_id": store.agent_id,
            "agent_name": store.agent_name,
            "memory_id": rec.id,
            "layer": rec.layer,
            "importance": rec.importance,
            "category": rec.category,
            "content": rec.content,
            "sleep_status": store.get_sleep_status(auto_prune=False),
        }
    )


@mcp.tool()
def recall_memory(query: str, top_k: int = 5, include_archived: bool = True, scope: str = "all") -> str:
    """跨 AI 本地混合语义回忆（ONNX 语义 + jieba BM25 × 遗忘保留分）。scope='all'|'self'|'<peer_id>'，伙伴记忆严格只读。"""
    layer_filter = None if include_archived else "working"
    tagged: list[tuple[str, str, bool, object]] = []
    scope_clean = (scope or "all").strip()

    if scope_clean in ("all", "self", store.agent_id):
        for r in store.list_memories(layer=layer_filter, limit=1000):
            tagged.append((store.agent_id, store.agent_name, True, r))
    if scope_clean == "all":
        for pid, pname, rec in store.get_peer_records_for_recall(include_archived=include_archived):
            tagged.append((pid, pname, False, rec))
    elif scope_clean not in ("self", store.agent_id):
        for pid, pname, rec in store.get_peer_records_for_recall(agent_id=scope_clean, include_archived=include_archived):
            tagged.append((pid, pname, False, rec))

    if not tagged:
        return _json_resp({"query": query, "scope": scope_clean, "matches": [], "note": "目标范围内记忆库为空。"})

    hits = rank_multi_agent_memories(query, embedder.embed_query(query), tagged, top_k=top_k)  # type: ignore[arg-type]
    results = []
    for h in hits:
        if h.is_self:
            store.touch_memory(h.record.id, wake_archived=True)
        results.append(
            {
                "agent_id": h.agent_id,
                "agent_name": h.agent_name,
                "is_self": h.is_self,
                "read_only": not h.is_self,
                "id": h.record.id,
                "layer": h.record.layer,
                "category": h.record.category,
                "tags": h.record.tags,
                "importance": h.record.importance,
                "access_count": h.record.access_count + (1 if h.is_self else 0),
                "content": h.record.content,
                "scores": {
                    "final": h.final_score,
                    "relevance": h.relevance,
                    "raw_cosine": h.raw_cosine,
                    "semantic_norm": h.semantic_norm,
                    "bm25_norm": h.bm25_norm,
                    "retention": h.retention,
                },
            }
        )
    return _json_resp({"query": query, "scope": scope_clean, "matches": results})


@mcp.tool()
def list_memories(layer: str = "working", limit: int = 30, agent_id: str = "") -> str:
    """透明列出记忆与实时保留分（默认自身；可传指定伙伴 agent_id 或 'all'，按鲜活度优先排序）。"""
    aid = (agent_id or "").strip()
    if aid and aid not in ("self", store.agent_id, "all"):
        return _json_resp(store.read_peer_memories(agent_id=aid, layer=layer, limit=limit, include_core=False))

    layer_arg = None if layer == "all" else layer
    fetch_limit = max(limit * 5, 200)
    now = now_utc()
    out = []

    def _entry(rec, rec_aid: str, rec_name: str, is_self: bool) -> dict:
        ret = calc_retention_score(
            rec.last_accessed,
            rec.importance,
            rec.access_count,
            now=now,
            base_days=BASE_STABILITY_DAYS,
            imp_factor=IMPORTANCE_STABILITY_FACTOR,
            acc_factor=ACCESS_STABILITY_FACTOR,
            is_anchor=rec.category.lower() in ANCHOR_CATEGORIES,
            anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
            anchor_bonus=ANCHOR_RETENTION_BONUS,
        )
        return {
            "agent_id": rec_aid,
            "agent_name": rec_name,
            "is_self": is_self,
            "read_only": not is_self,
            "id": rec.id,
            "layer": rec.layer,
            "category": rec.category,
            "importance": rec.importance,
            "access_count": rec.access_count,
            "retention": ret,
            "reviewed": bool(rec.reviewed_at),
            "tags": rec.tags,
            "last_accessed": rec.last_accessed,
            "content": rec.content,
        }

    for r in store.list_memories(layer=layer_arg, limit=fetch_limit):
        out.append(_entry(r, store.agent_id, store.agent_name, True))
    if aid == "all":
        for pid, pname, r in store.get_peer_records_for_recall(include_archived=(layer != "working"), limit_per_peer=fetch_limit):
            if not layer_arg or r.layer == layer_arg:
                out.append(_entry(r, pid, pname, False))

    out.sort(key=lambda x: (x["retention"], x["last_accessed"]), reverse=True)
    return _json_resp({"agent_scope": aid or store.agent_id, "layer": layer, "count": len(out[:limit]), "items": out[:limit]})


@mcp.tool()
def list_agents() -> str:
    """列出同一共享根目录（~/.our-live/agents/）下全部 AI 伙伴及读写权限状态。"""
    agents = store.list_agents()
    return _json_resp({"self_agent_id": store.agent_id, "self_agent_name": store.agent_name, "count": len(agents), "agents": agents})


@mcp.tool()
def read_peer_memories(agent_id: str = "", limit: int = 10, include_core: bool = False) -> str:
    """严格只读串门工具：查看其他 AI 伙伴记录的用户近期动态（留空聚合全部伙伴；指定 agent_id 可按需含对方 core_memory.md）。"""
    return _json_resp(store.read_peer_memories(agent_id=agent_id.strip(), layer="working", limit=limit, include_core=include_core))


@mcp.tool()
def update_memory(
    memory_id: int,
    content: str,
    importance: int | None = None,
    tags: str | None = None,
    category: str | None = None,
    layer: str | None = None,
) -> str:
    """覆写更新【当前 AI 自己】的已有记忆并刷新本地向量。"""
    existing = store.get_memory(memory_id)
    if not existing:
        return _json_resp({"error": f"未在当前 AI（{store.agent_id}）的记忆库中找到 memory_id={memory_id}"})
    emb_bytes = embedder.embed_document(f"{content} {tags if tags is not None else existing.tags}")
    updated = store.update_memory(memory_id, content=content, embedding=emb_bytes, importance=importance, tags=tags, category=category, layer=layer)
    return _json_resp({"action": "updated", "agent_id": store.agent_id, "id": updated.id, "layer": updated.layer, "importance": updated.importance, "content": updated.content})


@mcp.tool()
def forget_memory(memory_id: int, hard_delete: bool = False) -> str:
    """遗忘【当前 AI 自己】的某条记忆：默认归档至冷库，hard_delete=True 彻底删除。"""
    if hard_delete:
        return _json_resp({"action": "deleted" if store.delete_memory(memory_id) else "not_found", "agent_id": store.agent_id, "id": memory_id})
    return _json_resp({"action": "archived" if store.archive_memory(memory_id) else "not_found", "agent_id": store.agent_id, "id": memory_id})


@mcp.tool()
def read_core_memory() -> str:
    """读取自身核心皮层 core_memory.md 与自我手记 self_note.md，自动归档自身过期琐事，并返回双水位与伙伴近期只读摘要。"""
    text = store.read_core_memory()
    chars = len(text)
    sleep_status = store.get_sleep_status(auto_prune=True)
    peers = [a for a in store.list_agents() if not a["is_self"]]
    return _json_resp(
        {
            "agent_id": store.agent_id,
            "agent_name": store.agent_name,
            "chars": chars,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "over_soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and chars > CORE_MEMORY_SOFT_LIMIT_CHARS,
            "sleep_status": sleep_status,
            "portrait_status": store.get_portrait_status(),
            "self_reflection_status": store.get_self_reflection_status(),
            "self_note": store.read_self_note_text(),
            "peers": [{"agent_id": p["agent_id"], "display_name": p["display_name"], "working_count": p["working_count"], "last_activity": p["last_activity"]} for p in peers],
            "peer_recent_highlights": store.get_peer_highlights(top_k=PEER_SESSION_TOP_K),
            "content": text,
        }
    )


@mcp.tool()
def update_core_memory(new_content: str) -> str:
    """覆写自身核心皮层 core_memory.md（软上限 2500 字不截断；实质变化 >= 8% 时单次最多 +1 轮计入镜像册水位）。"""
    return _json_resp({"action": "core_memory_updated", **store.write_core_memory(new_content)})


@mcp.tool()
def sleep_consolidate(apply: bool = False) -> str:
    """对自身海马体执行睡眠重放整理：apply=False 预览，apply=True 归档低分琐事并重置睡眠水位与审阅时间戳。"""
    working = store.list_memories(layer="working", limit=1000)
    now = now_utc()
    to_archive, promote_candidates, kept = [], [], []
    for r in working:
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
        entry = {"id": r.id, "category": r.category, "importance": r.importance, "access_count": r.access_count, "retention": ret, "reviewed": bool(r.reviewed_at), "content": r.content}
        if ret < FORGET_THRESHOLD:
            to_archive.append(entry)
            if apply:
                store.archive_memory(r.id)
        else:
            kept.append(entry)
            if not r.reviewed_at and (r.importance >= PROMOTE_MIN_IMPORTANCE or r.access_count >= PROMOTE_MIN_ACCESS or is_anchor):
                promote_candidates.append(entry)

    completed_at = store.mark_sleep_completed() if apply else ""
    return _json_resp(
        {
            "agent_id": store.agent_id,
            "applied": apply,
            "completed_at": completed_at,
            "forget_threshold": FORGET_THRESHOLD,
            "kept_working_count": len(kept),
            "archived_count": len(to_archive),
            "archived_items": to_archive,
            "promote_candidates": promote_candidates,
            "sleep_status": store.get_sleep_status(now=now, auto_prune=False),
            "portrait_status": store.get_portrait_status(),
        }
    )


@mcp.tool()
def read_portrait(include_history: bool = False, snapshot_filename: str = "") -> str:
    """
    读取共享「用户成长镜像册」（portrait.md）及全局最新执笔状态；
    include_history=True 列出 portraits/ 历代 AI 署名快照；传入 snapshot_filename 安全读取指定历史快照。
    """
    return _json_resp(store.read_portrait(include_history=include_history, snapshot_filename=snapshot_filename))


@mcp.tool()
def update_portrait(content: str, author: str = "", summary: str = "") -> str:
    """
    更新共享「用户成长镜像册」（portrait.md）并归档不可变快照与全局 portrait_meta.json。
    主角必须是【执笔 AI 眼中的用户本人】（切勿写成 AI 自传），author 留空时自动回退 OUR_LIVE_AGENT_NAME。
    """
    try:
        return _json_resp(store.write_portrait(content=content, author=author, summary=summary))
    except ValueError as exc:
        return _json_resp({"error": str(exc)})


@mcp.tool()
def read_self_note(include_history: bool = False, snapshot_filename: str = "") -> str:
    """
    读取【当前 AI 自己】的流动「自我认知与关系手记」（self_note.md）及自省水位；
    include_history=True 列出 self_notes/ 历代快照；传入 snapshot_filename 读取指定历史快照。
    """
    return _json_resp(store.read_self_note(include_history=include_history, snapshot_filename=snapshot_filename))


@mcp.tool()
def update_self_note(content: str = "", summary: str = "", keep_unchanged: bool = False) -> str:
    """
    由【当前 AI 自己】自主执笔更新流动的「自我认知与关系手记」（正文建议 300~550 字），归档快照并重置自省水位；
    若确认无质变可传 keep_unchanged=True 仅重置计数，不硬写。严禁演戏或虚构人类生理情感。
    """
    try:
        return _json_resp(store.write_self_note(content=content, summary=summary, keep_unchanged=keep_unchanged))
    except ValueError as exc:
        return _json_resp({"error": str(exc)})


@mcp.tool()
def memory_stats() -> str:
    """查看自身统计、同目录 AI 伙伴列表、睡眠水位、镜像册水位与自省水位。"""
    return _json_resp(store.get_stats(auto_prune=True))


if __name__ == "__main__":
    mcp.run(transport="stdio")
