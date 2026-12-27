"""
our-live 常驻本地记忆 MCP Server（v1.2.0）。
使用官方 MCP Python SDK (stdio 传输)，在常驻进程内保持 ONNX 中文向量模型热加载，
提供毫秒级混合语义回忆、零定时任务高水位睡眠、以及多 AI 署名共写「成长镜像册」工具（共 12 个工具）。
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
    PROMOTE_MIN_ACCESS,
    PROMOTE_MIN_IMPORTANCE,
)
from decay import calc_retention_score, now_utc  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from scoring import rank_memories  # noqa: E402
from store import MemoryStore  # noqa: E402

mcp = MCPServer("our-live-memory")
store = MemoryStore()
embedder = LocalEmbedder()


def _json_resp(data: dict | list) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


@mcp.tool()
def remember(
    content: str,
    importance: int = 3,
    tags: str = "",
    category: str = "general",
) -> str:
    """
    将一条新记忆写入海马体短期动态池（自动生成本地 ONNX 中文向量并查重，同时返回当前睡眠水位）。

    Args:
        content: 精炼清晰的记忆内容（建议 1~2 句话，写清主语与事实）。
        importance: 情绪/重要度权重 1~5（1=临时琐事, 3=常规动态, 4=重要习惯/节点, 5=核心转折）。
        tags: 逗号分隔的辅助检索标签（例如 "阅读,读书笔记,习惯"）。
        category: 分类标签（anchor=情感锚点/真诚闲聊共鸣享1.6倍抗遗忘加成；其余如 project / preference / life / study / milestone / chat）。
    """
    emb_bytes = embedder.embed_document(f"{content} {tags}")
    new_vec = LocalEmbedder.bytes_to_vec(emb_bytes)

    existing_all = store.list_memories(limit=500)
    for rec in existing_all:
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
                        "similarity": round(sim, 4),
                        "memory_id": updated.id if updated else rec.id,
                        "content": content,
                        "sleep_status": store.get_sleep_status(auto_prune=False),
                    }
                )

    rec = store.add_memory(
        content=content,
        embedding=emb_bytes,
        importance=importance,
        tags=tags,
        category=category,
        layer="working",
    )
    return _json_resp(
        {
            "action": "created",
            "memory_id": rec.id,
            "layer": rec.layer,
            "importance": rec.importance,
            "category": rec.category,
            "content": rec.content,
            "sleep_status": store.get_sleep_status(auto_prune=False),
        }
    )


@mcp.tool()
def recall_memory(
    query: str,
    top_k: int = 5,
    include_archived: bool = True,
) -> str:
    """
    混合语义回忆：结合本地 ONNX 中文语义向量 + jieba BM25 词面匹配 × 艾宾浩斯遗忘保留分。
    支持跨词联想，并带底噪阈值防止无关误触发；命中后自动触发赫布强化（冷库满 2 次自动复活回海马体）。
    """
    layer_filter = None if include_archived else "working"
    records = store.list_memories(layer=layer_filter, limit=1000)
    if not records:
        return _json_resp({"query": query, "matches": [], "note": "记忆库目前为空。"})

    q_vec = embedder.embed_query(query)
    hits = rank_memories(query, q_vec, records, top_k=top_k)

    results = []
    for h in hits:
        store.touch_memory(h.record.id, wake_archived=True)
        results.append(
            {
                "id": h.record.id,
                "layer": h.record.layer,
                "category": h.record.category,
                "tags": h.record.tags,
                "importance": h.record.importance,
                "access_count": h.record.access_count + 1,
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

    return _json_resp({"query": query, "matches": results})


@mcp.tool()
def list_memories(layer: str = "working", limit: int = 30) -> str:
    """透明查看记忆列表及每条记忆当前的实时保留分。"""
    layer_arg = None if layer == "all" else layer
    records = store.list_memories(layer=layer_arg, limit=limit)
    now = now_utc()
    out = []
    for r in records:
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
        out.append(
            {
                "id": r.id,
                "layer": r.layer,
                "category": r.category,
                "importance": r.importance,
                "access_count": r.access_count,
                "retention": ret,
                "reviewed": bool(r.reviewed_at),
                "tags": r.tags,
                "last_accessed": r.last_accessed,
                "content": r.content,
            }
        )
    out.sort(key=lambda x: x["retention"], reverse=True)
    return _json_resp({"layer": layer, "count": len(out), "items": out})


@mcp.tool()
def update_memory(
    memory_id: int,
    content: str,
    importance: int | None = None,
    tags: str | None = None,
    category: str | None = None,
    layer: str | None = None,
) -> str:
    """覆写更新已有记忆（用于状态变化时直接替换旧状态，避免历史冲突）。"""
    existing = store.get_memory(memory_id)
    if not existing:
        return _json_resp({"error": f"未找到 memory_id={memory_id}"})

    merged_tags = tags if tags is not None else existing.tags
    emb_bytes = embedder.embed_document(f"{content} {merged_tags}")
    updated = store.update_memory(
        memory_id,
        content=content,
        embedding=emb_bytes,
        importance=importance,
        tags=tags,
        category=category,
        layer=layer,
    )
    return _json_resp(
        {
            "action": "updated",
            "id": updated.id,
            "layer": updated.layer,
            "importance": updated.importance,
            "content": updated.content,
        }
    )


@mcp.tool()
def forget_memory(memory_id: int, hard_delete: bool = False) -> str:
    """主动遗忘某条记忆：默认沉入冷库（archive），指定 hard_delete=True 则彻底删除。"""
    if hard_delete:
        ok = store.delete_memory(memory_id)
        return _json_resp({"action": "deleted" if ok else "not_found", "id": memory_id})
    ok = store.archive_memory(memory_id)
    return _json_resp({"action": "archived" if ok else "not_found", "id": memory_id})


@mcp.tool()
def read_core_memory() -> str:
    """
    读取长期核心皮层记忆（core_memory.md）全文，同时自动静默归档过期琐事并返回睡眠水位与成长镜像册水位。
    """
    text = store.read_core_memory()
    chars = len(text)
    sleep_status = store.get_sleep_status(auto_prune=True)
    portrait_status = store.get_portrait_status()
    return _json_resp(
        {
            "chars": chars,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "over_soft_limit": (
                CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and chars > CORE_MEMORY_SOFT_LIMIT_CHARS
            ),
            "sleep_status": sleep_status,
            "portrait_status": portrait_status,
            "content": text,
        }
    )


@mcp.tool()
def update_core_memory(new_content: str) -> str:
    """
    覆写长期核心皮层记忆（core_memory.md）。建议保持精炼（软上限 2500 字，不会截断），
    细节留在无上限的 memory.db，以覆写代替追加；实质变化会自动按轮次（单次最多 +1）计入成长镜像册触发水位。
    """
    info = store.write_core_memory(new_content)
    return _json_resp({"action": "core_memory_updated", **info})


@mcp.tool()
def sleep_consolidate(apply: bool = False) -> str:
    """
    睡眠重放整理：
    - 计算所有海马体记忆的实时衰减分；
    - 识别低于遗忘阈值的条目（apply=True 时自动沉入冷库）；
    - 筛出尚未审阅的高重要度、高频或情感锚点条目作为晋升长期核心皮层的候选；
    - apply=True 时同步重置睡眠水位计数器与审阅时间戳，防止重复误触发。
    """
    working = store.list_memories(layer="working", limit=1000)
    now = now_utc()
    to_archive = []
    promote_candidates = []
    kept = []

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
        entry = {
            "id": r.id,
            "category": r.category,
            "importance": r.importance,
            "access_count": r.access_count,
            "retention": ret,
            "reviewed": bool(r.reviewed_at),
            "content": r.content,
        }
        if ret < FORGET_THRESHOLD:
            to_archive.append(entry)
            if apply:
                store.archive_memory(r.id)
        else:
            kept.append(entry)
            if not r.reviewed_at and (
                r.importance >= PROMOTE_MIN_IMPORTANCE
                or r.access_count >= PROMOTE_MIN_ACCESS
                or is_anchor
            ):
                promote_candidates.append(entry)

    completed_at = store.mark_sleep_completed() if apply else ""

    return _json_resp(
        {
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
def read_portrait(include_history: bool = False) -> str:
    """
    读取「成长镜像册」最新一页侧写（data/portrait.md）及当前镜像册更新水位；
    设置 include_history=True 可同时列出 data/portraits/ 中不同时期与不同 AI 执笔的历史快照清单。
    """
    return _json_resp(store.read_portrait(include_history=include_history))


@mcp.tool()
def update_portrait(content: str, author: str, summary: str = "") -> str:
    """
    由当前 AI 执笔更新「成长镜像册」新一页（data/portrait.md），并自动向 data/portraits/ 归档一份不可变历史快照，
    同时清零深层记忆变化量计数器。

    Args:
        content: 真诚、克制、有具体事件支撑的流动侧写正文（严禁巴纳姆效应与廉价彩虹屁）。
        author: 必填！执笔的真实 AI 模型与平台署名（如 "Gemini (Antigravity)" / "Claude Code" / "DeepSeek Harness" / "Codex"）。
        summary: 可选，一句话概括本页相比上一页看见的新变化。
    """
    try:
        info = store.write_portrait(content=content, author=author, summary=summary)
        return _json_resp(info)
    except ValueError as exc:
        return _json_resp({"error": str(exc)})


@mcp.tool()
def read_portrait_snapshot(filename: str) -> str:
    """读取成长镜像册中某一页由历史时期或其他 AI 执笔的归档快照（仅传入文件名，如 2026-12-27_1835_Gemini-Antigravity.md）。"""
    return _json_resp(store.read_portrait_snapshot(filename))


@mcp.tool()
def memory_stats() -> str:
    """查看 our-live 记忆库整体统计信息、高水位睡眠状态与成长镜像册级联水位。"""
    return _json_resp(store.get_stats(auto_prune=True))


if __name__ == "__main__":
    mcp.run(transport="stdio")
