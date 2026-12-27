"""
our-live v1.1.0 端到端实测验证脚本：
1. 本地 ONNX 中文向量模型加载与热推理耗时测试
2. 跨词语义联想测试 + 误触发拦截测试
3. 虚拟时间快进（0 / 7 / 15 / 30 / 60 天）艾宾浩斯衰减 + 赫布强化对比
4. SessionStart 钩子子进程实测（耗时 + 零消耗自动归档过期琐事 + 高水位提示）
5. v1.1.0 纯高水位自动睡眠（无时间锁触发 + 整理后重置防死循环）与 2500 字软上限校验
6. MCP Server 工具注册与状态校验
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
TMP_DATA = PLUGIN_ROOT / "tests" / "_tmp_test_data"

# 测试前使用隔离临时目录，不污染真实 data/
if TMP_DATA.exists():
    shutil.rmtree(TMP_DATA)
TMP_DATA.mkdir(parents=True, exist_ok=True)
os.environ["OUR_LIVE_DATA_DIR"] = str(TMP_DATA)

sys.path.insert(0, str(SERVER_DIR))

from config import CORE_MEMORY_SOFT_LIMIT_CHARS, FORGET_THRESHOLD, LOCAL_MODEL_DIR  # noqa: E402
from decay import calc_retention_score, now_utc  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from scoring import rank_memories  # noqa: E402
from store import MemoryStore  # noqa: E402


def main() -> None:
    embedder = LocalEmbedder(model_dir=LOCAL_MODEL_DIR)
    store = MemoryStore(db_path=TMP_DATA / "memory.db", core_path=TMP_DATA / "core_memory.md")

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
        store.add_memory(text, emb, importance=imp, tags=tags, category=cat)

    records = store.list_memories()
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
    for name, imp, acc, is_anc in [
        ("琐事(1,0)", 1, 0, False),
        ("普通(3,0)", 3, 0, False),
        ("反复(3,5)", 3, 5, False),
        ("普通高优(4,0)", 4, 0, False),
        ("情感锚点(4,0)", 4, 0, True),
    ]:
        vals = [
            calc_retention_score(iso_t0, imp, acc, now=base_now + timedelta(days=d), is_anchor=is_anc)
            for d in (0, 7, 15, 30, 60)
        ]
        marks = " | ".join(f"{v:.2f}{'*' if v < FORGET_THRESHOLD else ' '}" for v in vals)
        print(f"  {name:<12}: {marks}")
    r_norm_30 = calc_retention_score(iso_t0, 4, 0, now=base_now + timedelta(days=30), is_anchor=False)
    r_anc_30 = calc_retention_score(iso_t0, 4, 0, now=base_now + timedelta(days=30), is_anchor=True)
    assert r_anc_30 > r_norm_30, "情感锚点在第 30 天的保留分应显著高于同重要度普通记忆！"

    print("\n=== 4. v1.1.0 零时间锁高水位自动睡眠 + 零消耗懒归档 + 2500 字软上限校验 ===")
    # 写入一条 20 天前的 1 星琐事（应被 SessionStart 自动零消耗沉入冷库）
    old_ts = (base_now - timedelta(days=20)).isoformat()
    store.add_memory("20天前顺口提的一条外卖券琐事", None, importance=1, category="chat", created_at=old_ts, last_accessed=old_ts)
    # 同秒内继续写入达到高水位（总共 6 条新写入，零时间间隔！）
    store.add_memory("同秒高频聊出的第 6 条测试记忆", None, importance=4, category="milestone")

    st_before = store.get_sleep_status(auto_prune=False)
    print(f"写入 6 条后（0 天间隔）水位: sleep_due={st_before['sleep_due']}, reasons={st_before['reasons']}")
    assert st_before["sleep_due"] is True, "高频短时写入应立即触发高水位睡眠，不应被时间锁住！"

    # 校验 2500 字软上限（2000 字不超限，2600 字提示超限但不截断）
    assert CORE_MEMORY_SOFT_LIMIT_CHARS == 2500
    w2000 = store.write_core_memory("测" * 2000)
    assert w2000["over_soft_limit"] is False and w2000["char_count"] == 2000
    w2600 = store.write_core_memory("测" * 2600)
    assert w2600["over_soft_limit"] is True and w2600["char_count"] == 2600
    print(f"软上限校验 PASS: soft_limit={CORE_MEMORY_SOFT_LIMIT_CHARS}, 2000字={w2000['over_soft_limit']}, 2600字={w2600['over_soft_limit']}（完整未截断）")

    print("\n=== 5. SessionStart 钩子实测（耗时 + 自动归档过期琐事 + 高水位提醒注入） ===")
    store.write_core_memory("# 核心皮层测试\n这是一条测试用核心记忆。")
    env = os.environ.copy()
    env["OUR_LIVE_DATA_DIR"] = str(TMP_DATA)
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
    assert "长期核心记忆" in injected and "近期海马体动态" in injected
    assert "睡眠整理水位提示" in injected, "达到高水位时应在开场注入提醒！"
    archived_after_hook = store.list_memories(layer="archive")
    assert len(archived_after_hook) == 1, f"期望过期琐事被自动归档 1 条，实际 {len(archived_after_hook)}"
    print(f"零消耗自动归档 PASS: 过期琐事已自动移入冷库 ({len(archived_after_hook)} 条)")

    # 校验睡眠完成后水位重置，绝不死循环重复触发
    store.mark_sleep_completed()
    st_after = store.get_sleep_status(auto_prune=False)
    print(f"睡眠整理完成后水位重置: sleep_due={st_after['sleep_due']}, writes={st_after['writes_since_sleep']}, unreviewed_promote={st_after['unreviewed_promote_count']}")
    assert st_after["sleep_due"] is False, "睡眠完成后必须重置水位，防止死循环触发！"

    print("\n=== 6. MCP Server 模块与工具注册校验 ===")
    import memory_mcp  # noqa: E402

    tools = list(memory_mcp.mcp._tool_manager._tools.keys())
    print(f"已注册 MCP 工具 ({len(tools)} 个): {tools}")
    assert "remember" in tools and "recall_memory" in tools and "sleep_consolidate" in tools

    shutil.rmtree(TMP_DATA, ignore_errors=True)
    print("\nALL v1.1.0 CHECKS PASSED!")


if __name__ == "__main__":
    main()
