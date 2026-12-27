"""
our-live v1.3.0 端到端实测验证脚本：
1. 本地 ONNX 中文向量模型加载与热推理耗时测试
2. 跨词语义联想测试 + 误触发拦截测试
3. 虚拟时间快进：艾宾浩斯遗忘 + 赫布强化 + 情感锚点 1.6x 加成对比
4. v1.1.0 零时间锁高水位自动睡眠 + 零消耗懒归档 + 2500 字软上限校验
5. v1.2.0 多 AI 署名「成长镜像册」防单次打爆 & 级联触发校验
6. v1.3.0 统一根目录多 AI 独立日记本 + 严格只读串门 + 跨 AI 联合召回 & 零改写校验
7. SessionStart 钩子实测（耗时 + 跨 AI 只读近况 + 绝不注入对方 core_memory 或 portrait 正文）
8. MCP Server 模块与 14 个工具注册校验
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = PLUGIN_ROOT / "server"
TMP_HOME = PLUGIN_ROOT / "tests" / "_tmp_test_home"

if TMP_HOME.exists():
    shutil.rmtree(TMP_HOME)
TMP_HOME.mkdir(parents=True, exist_ok=True)

# 隔离测试根目录，绝不触碰用户真实 ~/.our-live
os.environ["OUR_LIVE_HOME"] = str(TMP_HOME)
os.environ["OUR_LIVE_AGENT_ID"] = "gemini-antigravity"
os.environ["OUR_LIVE_AGENT_NAME"] = "Gemini (Antigravity)"
os.environ.pop("OUR_LIVE_DATA_DIR", None)

sys.path.insert(0, str(SERVER_DIR))

from config import CORE_MEMORY_SOFT_LIMIT_CHARS, FORGET_THRESHOLD, LOCAL_MODEL_DIR  # noqa: E402
from decay import calc_retention_score, now_utc  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from scoring import rank_memories, rank_multi_agent_memories  # noqa: E402
from store import MemoryStore  # noqa: E402


def main() -> None:
    embedder = LocalEmbedder(model_dir=LOCAL_MODEL_DIR)
    store_a = MemoryStore(
        db_path=TMP_HOME / "agents" / "gemini-antigravity" / "memory.db",
        core_path=TMP_HOME / "agents" / "gemini-antigravity" / "core_memory.md",
        portrait_path=TMP_HOME / "portrait.md",
        portraits_dir=TMP_HOME / "portraits",
        agent_id="gemini-antigravity",
        agent_name="Gemini (Antigravity)",
        agents_dir=TMP_HOME / "agents",
    )

    print("=== 1. 本地 ONNX 中文向量模型加载与推理耗时 ===")
    t0 = time.perf_counter()
    _ = embedder.embed_document("模型预热测试")
    t_load = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    _ = embedder.embed_query("热推理延迟测试")
    t_warm = (time.perf_counter() - t1) * 1000
    print(f"首次加载+编码: {t_load:.1f} ms | 常驻后单次热推理: {t_warm:.1f} ms")

    print("\n=== 2. 写入测试记忆并测试跨词语义检索 & 防误触发 ===")
    samples = [
        ("正在构思一部关于火星地下温室农业的短篇故事，主角是一名研究极端环境生态循环的植物学家。", 5, "火星,温室,科幻,植物", "project"),
        ("上周末在阳台新养了一只叫“豆包”的橘猫，每天早上七点准时蹲在门边要猫粮。", 3, "豆包,橘猫,宠物", "life"),
        ("用 Docker Compose 搭了一套本地 PostgreSQL 加 Redis 开发测试环境。", 2, "Docker,PostgreSQL,Redis", "study"),
        ("讨论过人脑记忆是靠海马体快缓存加夜间睡眠重放写入皮层权重，遗忘是最强减噪优化算法。", 4, "人脑记忆,海马体,睡眠重放", "chat"),
    ]
    for text, imp, tags, cat in samples:
        emb = embedder.embed_document(f"{text} {tags}")
        store_a.add_memory(text, emb, importance=imp, tags=tags, category=cat)

    records = store_a.list_memories()
    queries = [
        ("跨词语义测试（无原词重合）", "之前聊的那个外星基地种菜的小说设定", True),
        ("专有名词混合测试", "之前怎么用 Docker Compose 配数据库的", True),
        ("跨词概念测试", "大脑晚上睡觉整理神经突触的原理", True),
        ("无关误触发拦截测试 A", "今天中午食堂吃黄焖鸡还是牛肉面", False),
        ("无关误触发拦截测试 B", "操作系统里的死锁和银行家算法怎么算", False),
    ]
    all_passed = True
    for label, q, expect_hit in queries:
        q_vec = embedder.embed_query(q)
        hits = rank_memories(q, q_vec, records, top_k=3)
        ok = bool(hits) == expect_hit
        if not ok:
            all_passed = False
        print(f"[{'PASS' if ok else 'FAIL'}] {label}: 「{q}」 -> {'命中 ' + hits[0].record.category if hits else '已拦截'}")
    assert all_passed, "部分语义检索用例失败！"

    print("\n=== 3. 虚拟时间快进：艾宾浩斯遗忘 + 赫布强化 + 情感锚点 1.6x 加成对比 ===")
    base_now = now_utc()
    iso_t0 = base_now.isoformat()
    r_norm_30 = calc_retention_score(iso_t0, 4, 0, now=base_now + timedelta(days=30), is_anchor=False)
    r_anc_30 = calc_retention_score(iso_t0, 4, 0, now=base_now + timedelta(days=30), is_anchor=True)
    assert r_anc_30 > r_norm_30
    print(f"30 天对比：普通高优 {r_norm_30:.2f} < 情感锚点 {r_anc_30:.2f} PASS")

    print("\n=== 4. v1.1.0 零时间锁高水位自动睡眠 + 2500 字软上限校验 ===")
    old_ts = (base_now - timedelta(days=20)).isoformat()
    store_a.add_memory("20天前顺口提的一条外卖券琐事", None, importance=1, category="chat", created_at=old_ts, last_accessed=old_ts)
    store_a.add_memory("同秒高频聊出的第 6 条测试记忆", None, importance=4, category="milestone")
    assert store_a.get_sleep_status(auto_prune=False)["sleep_due"] is True
    assert CORE_MEMORY_SOFT_LIMIT_CHARS == 2500
    assert store_a.write_core_memory("测" * 2000)["over_soft_limit"] is False
    assert store_a.write_core_memory("测" * 2600)["over_soft_limit"] is True
    print("高水位睡眠 & 2500 字软上限 PASS")

    print("\n=== 5. v1.2.0 共享「成长镜像册」防单次打爆 & 多 AI 署名快照校验 ===")
    p1 = store_a.write_portrait("# 第一页测试侧写\n独特秘密标记_PORTRAIT_BODY_SECRET。", author="Gemini (Antigravity)", summary="初始测试页")
    assert p1["portrait_status"]["portrait_due"] is False
    base_core = "# 核心记忆\n" + ("这是稳定段落内容用于验证变化率门槛。" * 30)
    r_init = store_a.write_core_memory(base_core)
    assert r_init["counted_as_effective_update"] is True and r_init["portrait_status"]["portrait_due"] is False
    r_typo = store_a.write_core_memory(base_core + "！")
    assert r_typo["counted_as_effective_update"] is False
    store_a.write_core_memory("# 核心记忆 v2\n" + ("全新阶段项目主线与思考演进记录A。" * 25))
    r3 = store_a.write_core_memory("# 核心记忆 v3\n" + ("第三个阶段新目标与创作方向演化B。" * 25))
    assert r3["portrait_status"]["portrait_due"] is True
    assert "error" in store_a.read_portrait_snapshot("../core_memory.md")
    print("防单次打爆 & 级联触发 & 防路径穿越 PASS")

    print("\n=== 6. v1.3.0 多 AI 独立日记本 + 跨 AI 只读串门 + 联合召回校验 ===")
    store_b = MemoryStore(
        db_path=TMP_HOME / "agents" / "deepseek-harness" / "memory.db",
        core_path=TMP_HOME / "agents" / "deepseek-harness" / "core_memory.md",
        portrait_path=TMP_HOME / "portrait.md",
        portraits_dir=TMP_HOME / "portraits",
        agent_id="deepseek-harness",
        agent_name="DeepSeek Harness (测试伙伴)",
        agents_dir=TMP_HOME / "agents",
    )
    store_b.write_core_memory("# 对方专属人设核心\n绝不应在另一个 AI 开场自动注入的标记_PEER_CORE_SECRET")
    peer_text = "用户昨晚和我在电脑上尝试手冲耶加雪菲咖啡，说柑橘尾韵特别顺口。"
    peer_rec = store_b.add_memory(peer_text, embedder.embed_document(peer_text), importance=4, tags="咖啡,手冲", category="anchor")

    # 校验 list_agents 能同时看到自身（read_write）与伙伴（read_only）
    agents = store_a.list_agents()
    assert len(agents) == 2
    assert agents[0]["agent_id"] == "gemini-antigravity" and agents[0]["access"] == "read_write"
    assert agents[1]["agent_id"] == "deepseek-harness" and agents[1]["access"] == "read_only"

    # 校验跨 AI 联合检索能命中对方记下的手冲咖啡记忆，且不改动对方的 access_count
    q_coffee = "最近喝的那款带果香的手冲咖啡叫什么"
    tagged_all = [(store_a.agent_id, store_a.agent_name, True, r) for r in store_a.list_memories()]
    for pid, pname, rec in store_a.get_peer_records_for_recall():
        tagged_all.append((pid, pname, False, rec))
    hits_all = rank_multi_agent_memories(q_coffee, embedder.embed_query(q_coffee), tagged_all, top_k=3)
    assert hits_all and hits_all[0].agent_id == "deepseek-harness" and hits_all[0].is_self is False
    # 确认只读串门零改写对方 DB
    assert store_b.get_memory(peer_rec.id).access_count == 0
    # 校验 read_peer_memories 与路径穿越防护
    peer_view = store_a.read_peer_memories(agent_id="deepseek-harness", include_core=True)
    assert peer_view["read_only"] is True and peer_view["count"] == 1 and "PEER_CORE_SECRET" in peer_view["core_memory"]
    assert "error" in store_a.read_peer_memories(agent_id="../outside")
    # 校验多 AI 共享成长镜像册（B 续写后 A 立即能看见 2 页快照）
    p2 = store_b.write_portrait("# 第二页测试侧写\n不同 AI 看见的新侧面。", summary="伙伴续写")
    assert p2["author"] == "DeepSeek Harness (测试伙伴)"
    assert len(store_a.read_portrait(include_history=True)["snapshots"]) == 2
    print("多 AI 独立日记本 + 严格只读串门 + 跨 AI 语义召回 + 共享镜像册 PASS")

    print("\n=== 7. SessionStart 钩子实测（耗时 + 跨 AI 只读近况 + 严禁注入对方 core 或 portrait 正文） ===")
    env = os.environ.copy()
    env["OUR_LIVE_HOME"] = str(TMP_HOME)
    env["OUR_LIVE_AGENT_ID"] = "gemini-antigravity"
    env["OUR_LIVE_AGENT_NAME"] = "Gemini (Antigravity)"
    env.pop("OUR_LIVE_DATA_DIR", None)
    t_hook0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(SERVER_DIR / "session_hook.py")],
        input=json.dumps({"conversationId": "test-conv"}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=True,
    )
    t_hook = (time.perf_counter() - t_hook0) * 1000
    parsed = json.loads(proc.stdout)
    injected = parsed["injectSteps"][0]["systemMessage"]["systemMessage"]
    print(f"SessionStart 子进程总耗时: {t_hook:.1f} ms | 注入字符数: {len(injected)}")
    assert "我的长期核心记忆" in injected and "我的近期海马体动态" in injected
    assert "其他 AI 伙伴的近期动态" in injected and "耶加雪菲" in injected
    assert "PORTRAIT_BODY_SECRET" not in injected, "portrait.md 正文严禁在开场自动注入！"
    assert "PEER_CORE_SECRET" not in injected, "其他 AI 的 core_memory.md 严禁在开场自动注入！"
    assert len(store_a.list_memories(layer="archive")) == 1
    store_a.mark_sleep_completed()
    assert store_a.get_sleep_status(auto_prune=False)["sleep_due"] is False
    print("SessionStart 跨 AI 近况透传 + 零人设污染 + 零画像正文污染 PASS")

    print("\n=== 8. MCP Server 模块与 14 个工具注册校验 ===")
    import memory_mcp  # noqa: E402

    tools = list(memory_mcp.mcp._tool_manager._tools.keys())
    print(f"已注册 MCP 工具 ({len(tools)} 个): {tools}")
    for req in (
        "remember",
        "recall_memory",
        "list_memories",
        "list_agents",
        "read_peer_memories",
        "sleep_consolidate",
        "read_portrait",
        "update_portrait",
        "read_portrait_snapshot",
    ):
        assert req in tools
    assert len(tools) == 14

    shutil.rmtree(TMP_HOME, ignore_errors=True)
    print("\nALL v1.3.0 CHECKS PASSED!")


if __name__ == "__main__":
    main()
