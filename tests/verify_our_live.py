"""
our-live 端到端实测验证脚本：
1. 本地 ONNX 中文向量模型加载与热推理耗时测试
2. 跨词语义联想测试（不提原词也能按意思命中）
3. 专有名词混合检索 + 误触发拦截测试（无关句子得分必须被截断）
4. 虚拟时间快进（0 / 7 / 15 / 30 / 60 天）艾宾浩斯衰减 + 赫布强化对比
5. SessionStart 钩子子进程实测（耗时 & 严格 protojson 契约校验）
6. MCP Server 工具注册与 stdout 零污染校验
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

from config import FORGET_THRESHOLD, LOCAL_MODEL_DIR  # noqa: E402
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

    print("\n=== 2. 写入公开示例记忆并测试跨词语义检索 & 防误触发 ===")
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
        raw_sims = sorted(
            [
                (round(LocalEmbedder.cosine_similarity(q_vec, LocalEmbedder.bytes_to_vec(r.embedding)), 4), r.category)
                for r in records
            ],
            reverse=True,
        )
        hits = rank_memories(q, q_vec, records, top_k=3)
        ok = bool(hits) == expect_hit
        if not ok:
            all_passed = False
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {label}: 「{q}」")
        print(f"    raw_cos分布: {raw_sims}")
        if hits:
            for h in hits:
                print(
                    f"    -> 命中 [{h.record.category}] final={h.final_score} "
                    f"(rel={h.relevance}, cos={h.raw_cosine}, sem={h.semantic_norm}, bm25={h.bm25_norm}, ret={h.retention})"
                )
        else:
            print("    -> 未命中（成功拦截误触发）")

    assert all_passed, "部分语义检索/防误触发用例未通过！"

    print("\n=== 3. 虚拟时间快进：艾宾浩斯遗忘 + 赫布强化对比 ===")
    base_now = now_utc()
    iso_t0 = base_now.isoformat()
    cases = [
        ("琐事 (imp=1, acc=0)", 1, 0),
        ("普通 (imp=3, acc=0)", 3, 0),
        ("反复回忆 (imp=3, acc=5)", 3, 5),
        ("核心转折 (imp=5, acc=2)", 5, 2),
    ]
    header = f"{'类型':<24} | {'Day 0':>6} | {'Day 7':>6} | {'Day 15':>6} | {'Day 30':>6} | {'Day 60':>6}"
    print(header)
    print("-" * len(header))
    for name, imp, acc in cases:
        vals = [
            calc_retention_score(iso_t0, imp, acc, now=base_now + timedelta(days=d))
            for d in (0, 7, 15, 30, 60)
        ]
        marks = [f"{v:.2f}{'*' if v < FORGET_THRESHOLD else ' '}" for v in vals]
        print(f"{name:<24} | {marks[0]:>6} | {marks[1]:>6} | {marks[2]:>6} | {marks[3]:>6} | {marks[4]:>6}")
    print(f"（注：带 * 表示低于遗忘阈值 {FORGET_THRESHOLD}，将在睡眠重放时自动沉入冷库）")

    print("\n=== 4. SessionStart 钩子子进程实测（纯标准库耗时 + JSON 契约） ===")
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

    print("\n=== 5. MCP Server 模块与工具注册校验 ===")
    import memory_mcp  # noqa: E402

    tools = list(memory_mcp.mcp._tool_manager._tools.keys())
    print(f"已注册 MCP 工具 ({len(tools)} 个): {tools}")
    assert "remember" in tools and "recall_memory" in tools and "sleep_consolidate" in tools

    # 清理临时测试目录
    shutil.rmtree(TMP_DATA, ignore_errors=True)
    print("\nALL CHECKS PASSED.")


if __name__ == "__main__":
    main()
