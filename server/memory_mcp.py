"""
our-live 常驻本地记忆 MCP Server（v1.3.0）。
使用官方 MCP Python SDK (stdio 传输)，在常驻进程内保持 ONNX 中文向量模型热加载：
- 统一共享根目录（默认 ~/.our-live），所有 AI 各自读写自己的 agents/<agent_id>/ 日记本；
- 严格只读串门权限：可通过 recall_memory(scope="all")、list_agents()、read_peer_memories() 读取其他 AI 伙伴记录的用户近况；
- 共享多 AI 署名「成长镜像册」（portrait.md + portraits/），共 14 个标准 MCP 工具。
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
def remember(
    content: str,
    importance: int = 3,
    tags: str = "",
    category: str = "general",
) -> str:
    """
    将一条新记忆写入【当前 AI 自己专属】的海马体短期动态池（绝不修改其他 AI 伙伴的记忆库），
    自动生成本地 ONNX 中文向量并查重，同时返回当前睡眠水位。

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
                        "agent_id": store.agent_id,
                        "agent_name": store.agent_name,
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
def recall_memory(
    query: str,
    top_k: int = 5,
    include_archived: bool = True,
    scope: str = "all",
) -> str:
    """
    混合语义回忆（支持跨 AI 联合检索）：结合本地 ONNX 中文语义向量 + jieba BM25 × 艾宾浩斯遗忘保留分。
    命中自身记忆时自动赫布强化（冷库满 2 次复活）；命中其他 AI 伙伴记忆时严格只读并清晰标明归属伙伴，绝不篡改对方数据库。

    Args:
        query: 检索问题或线索（支持跨词语义联想）。
        top_k: 返回条数上限（默认 5）。
        include_archived: 是否同时检索冷档案库（默认 True）。
        scope: 检索范围："all"（默认，同时检索自身与全部其他 AI 伙伴）、"self"（仅检索自己）、或指定某个伙伴的 agent_id。
    """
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
        for pid, pname, rec in store.get_peer_records_for_recall(
            agent_id=scope_clean, include_archived=include_archived
        ):
            tagged.append((pid, pname, False, rec))

    if not tagged:
        return _json_resp({"query": query, "scope": scope_clean, "matches": [], "note": "目标范围内记忆库为空。"})

    q_vec = embedder.embed_query(query)
    hits = rank_multi_agent_memories(query, q_vec, tagged, top_k=top_k)  # type: ignore[arg-type]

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
    """
    透明查看记忆列表及实时保留分。
    默认查看当前 AI 自身记忆（agent_id="" 或 "self"）；传入其他伙伴 agent_id 可只读查看对方记忆；传入 "all" 合并查看全部 AI 记忆。
    """
    aid = (agent_id or "").strip()
    if aid and aid not in ("self", store.agent_id):
        if aid != "all":
            return _json_resp(store.read_peer_memories(agent_id=aid, layer=layer, limit=limit, include_core=False))

    layer_arg = None if layer == "all" else layer
    fetch_limit = max(limit * 5, 200)
    now = now_utc()
    out = []

    for r in store.list_memories(layer=layer_arg, limit=fetch_limit):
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
                "agent_id": store.agent_id,
                "agent_name": store.agent_name,
                "is_self": True,
                "read_only": False,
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

    if aid == "all":
        for pid, pname, r in store.get_peer_records_for_recall(include_archived=(layer != "working"), limit_per_peer=fetch_limit):
            if layer_arg and r.layer != layer_arg:
                continue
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
                    "agent_id": pid,
                    "agent_name": pname,
                    "is_self": False,
                    "read_only": True,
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

    out.sort(key=lambda x: (x["retention"], x["last_accessed"]), reverse=True)
    return _json_resp({"agent_scope": aid or store.agent_id, "layer": layer, "count": len(out[:limit]), "items": out[:limit]})


@mcp.tool()
def list_agents() -> str:
    """列出同一共享根目录（~/.our-live/agents/）下的全部 AI 记忆伙伴及读写权限状态。"""
    agents = store.list_agents()
    return _json_resp(
        {
            "self_agent_id": store.agent_id,
            "self_agent_name": store.agent_name,
            "count": len(agents),
            "agents": agents,
        }
    )


@mcp.tool()
def read_peer_memories(
    agent_id: str = "",
    limit: int = 10,
    include_core: bool = False,
) -> str:
    """
    只读串门工具：查看同一电脑上其他 AI 伙伴记录的关于用户的近期动态，用于了解用户跨平台近况。
    严格只读，无法修改对方数据；阅读时请勿冒充对方身份或套用对方人设。

    Args:
        agent_id: 可选，指定某位 AI 伙伴的 agent_id（如 "deepseek-harness" 或 "gemini-antigravity"）；留空则聚合全部其他伙伴的最新鲜活近况。
        limit: 返回条数上限（默认 10）。
        include_core: 指定 agent_id 时，是否同时只读查看对方的 core_memory.md（默认 False）。
    """
    return _json_resp(
        store.read_peer_memories(agent_id=agent_id.strip(), layer="working", limit=limit, include_core=include_core)
    )


@mcp.tool()
def update_memory(
    memory_id: int,
    content: str,
    importance: int | None = None,
    tags: str | None = None,
    category: str | None = None,
    layer: str | None = None,
) -> str:
    """覆写更新【当前 AI 自己】的已有记忆（用于状态变化时直接替换旧状态，避免历史冲突）。"""
    existing = store.get_memory(memory_id)
    if not existing:
        return _json_resp({"error": f"未在当前 AI（{store.agent_id}）的记忆库中找到 memory_id={memory_id}"})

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
            "agent_id": store.agent_id,
            "id": updated.id,
            "layer": updated.layer,
            "importance": updated.importance,
            "content": updated.content,
        }
    )


@mcp.tool()
def forget_memory(memory_id: int, hard_delete: bool = False) -> str:
    """主动遗忘【当前 AI 自己】的某条记忆：默认沉入冷库（archive），指定 hard_delete=True 则彻底删除。"""
    if hard_delete:
        ok = store.delete_memory(memory_id)
        return _json_resp({"action": "deleted" if ok else "not_found", "agent_id": store.agent_id, "id": memory_id})
    ok = store.archive_memory(memory_id)
    return _json_resp({"action": "archived" if ok else "not_found", "agent_id": store.agent_id, "id": memory_id})


@mcp.tool()
def read_core_memory() -> str:
    """
    读取【当前 AI 自己】的长期核心皮层记忆（core_memory.md）全文，自动静默归档自身过期琐事，
    同时返回睡眠水位、成长镜像册水位，以及同一电脑上其他 AI 伙伴的近期只读近况摘要（方便无钩子平台首轮知晓跨 AI 动态）。
    """
    text = store.read_core_memory()
    chars = len(text)
    sleep_status = store.get_sleep_status(auto_prune=True)
    portrait_status = store.get_portrait_status()
    peers = [a for a in store.list_agents() if not a["is_self"]]
    peer_highlights = store.get_peer_highlights(top_k=PEER_SESSION_TOP_K)
    return _json_resp(
        {
            "agent_id": store.agent_id,
            "agent_name": store.agent_name,
            "chars": chars,
            "soft_limit": CORE_MEMORY_SOFT_LIMIT_CHARS,
            "over_soft_limit": (
                CORE_MEMORY_SOFT_LIMIT_CHARS > 0 and chars > CORE_MEMORY_SOFT_LIMIT_CHARS
            ),
            "sleep_status": sleep_status,
            "portrait_status": portrait_status,
            "peers": [
                {
                    "agent_id": p["agent_id"],
                    "display_name": p["display_name"],
                    "working_count": p["working_count"],
                    "last_activity": p["last_activity"],
                }
                for p in peers
            ],
            "peer_recent_highlights": peer_highlights,
            "content": text,
        }
    )


@mcp.tool()
def update_core_memory(new_content: str) -> str:
    """
    覆写【当前 AI 自己】的长期核心皮层记忆（core_memory.md，绝不影响其他 AI）。
    建议保持精炼（软上限 2500 字，不会截断），实质变化会按轮次（单次最多 +1）计入成长镜像册触发水位。
    """
    info = store.write_core_memory(new_content)
    return _json_resp({"action": "core_memory_updated", **info})


@mcp.tool()
def sleep_consolidate(apply: bool = False) -> str:
    """
    对【当前 AI 自己】的海马体执行睡眠重放整理：
    - 计算自身所有海马体记忆的实时衰减分；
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
def read_portrait(include_history: bool = False) -> str:
    """
    读取全电脑共享的「成长镜像册」最新一页侧写（portrait.md）及当前更新水位；
    设置 include_history=True 可同时列出 portraits/ 中不同时期与不同 AI 执笔的全部历史快照清单。
    """
    return _json_resp(store.read_portrait(include_history=include_history))


@mcp.tool()
def update_portrait(content: str, author: str = "", summary: str = "") -> str:
    """
    由当前 AI 执笔更新共享「用户成长镜像册」新一页（portrait.md），并自动向 portraits/ 归档一份不可变历史快照，
    同时清零自身的深层记忆变化量计数器。
    注意：侧写的主角是【执笔 AI 眼中的用户本人】，请勿写成 AI 自己的自传或人设简介！

    Args:
        content: 面向【用户本人】的流动侧写正文——真诚、克制、有具体共处事件支撑（写你眼中的用户是什么样的人，严禁写成 AI 自传，也严禁巴纳姆套话与廉价彩虹屁）。
        author: 执笔的真实 AI 模型与平台署名（如 "Gemini (Antigravity)" / "DeepSeek Harness"）；留空时自动回退至 OUR_LIVE_AGENT_NAME。
        summary: 可选，一句话概括本页相比上一页看见的关于用户的新变化。
    """
    try:
        info = store.write_portrait(content=content, author=author, summary=summary)
        return _json_resp(info)
    except ValueError as exc:
        return _json_resp({"error": str(exc)})


@mcp.tool()
def read_portrait_snapshot(filename: str) -> str:
    """读取共享成长镜像册中某一页由历史时期或其他 AI 执笔的归档快照（仅传入文件名）。"""
    return _json_resp(store.read_portrait_snapshot(filename))


@mcp.tool()
def memory_stats() -> str:
    """查看当前 AI 记忆库统计、同目录其他 AI 伙伴列表、高水位睡眠状态与成长镜像册级联水位。"""
    return _json_resp(store.get_stats(auto_prune=True))


if __name__ == "__main__":
    mcp.run(transport="stdio")
