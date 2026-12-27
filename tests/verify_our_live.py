"""
our-live v1.2.0 端到端实测验证脚本：
1. 本地 ONNX 中文向量模型加载与热推理耗时测试
2. 跨词语义联想测试 + 误触发拦截测试
3. 虚拟时间快进：艾宾浩斯遗忘 + 赫布强化 + 情感锚点 1.6x 加成对比
4. v1.1.0 零时间锁高水位自动睡眠 + 零消耗懒归档 + 2500 字软上限校验
5. SessionStart 钩子实测（耗时 + 自动归档 + 水位提醒 + 严禁注入 portrait 正文）
6. v1.2.0 多 AI 署名「成长镜像册」级联触发（防单次大改打爆 + 不可变历史快照 + 重置防死循环）
7. MCP Server 12 个工具注册校验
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
    assert r_anc_30 > r_norm_30

    print("\n=== 4. v1.1.0 零时间锁高水位自动睡眠 + 零消耗懒归档 + 2500 字软上限校验 ===")
    old_ts = (base_now - timedelta(days=20)).isoformat()
    store.add_memory("20天前顺口提的一条外卖券琐事", None, importance=1, category="chat", created_at=old_ts, last_accessed=old_ts)
    store.add_memory("同秒高频聊出的第 6 条测试记忆", None, importance=4, category="milestone")

    st_before = store.get_sleep_status(auto_prune=False)
    assert st_before["sleep_due"] is True
    assert CORE_MEMORY_SOFT_LIMIT_CHARS == 2500
    w2000 = store.write_core_memory("测" * 2000)
    assert w2000["over_soft_limit"] is False and w2000["char_count"] == 2000
    w2600 = store.write_core_memory("测" * 2600)
    assert w2600["over_soft_limit"] is True and w2600["char_count"] == 2600
    print(f"高水位睡眠 & 2500 字软上限 PASS")

    print("\n=== 5. v1.2.0 多 AI 署名「成长镜像册」防单次打爆 & 级联触发校验 ===")
    # 先写一页初始画像重置计数器
    p1 = store.write_portrait("# 第一页测试侧写\n这是一个非常具体的独特秘密锚点词_PORTRAIT_BODY_SECRET。", author="Gemini (Antigravity)", summary="初始测试页")
    assert p1["portrait_status"]["portrait_due"] is False
    assert p1["portrait_status"]["snapshot_count"] == 1

    # 测试 5A：写一版基准 core_memory，然后只改 1 个标点（<8% 变化率） -> 不应计入有效更新！
    base_core = "# 核心记忆\n" + ("这是稳定段落内容用于验证变化率门槛。" * 30)
    r_init = store.write_core_memory(base_core)
    assert r_init["counted_as_effective_update"] is True
    assert r_init["portrait_status"]["effective_core_updates"] == 1
    assert r_init["portrait_status"]["portrait_due"] is False, "单次大重写绝对不能立刻触发画像！"

    r_typo = store.write_core_memory(base_core + "！")
    assert r_typo["counted_as_effective_update"] is False, "微小标点修改（<8%）不应计为有效深层更新！"
    assert r_typo["portrait_status"]["effective_core_updates"] == 1

    # 测试 5B：再经历第 2 轮、第 3 轮实质大变动 -> 达到 3 轮触发 portrait_due = True！
    r2 = store.write_core_memory("# 核心记忆 v2\n" + ("全新阶段项目主线与思考演进记录A。" * 25))
    assert r2["portrait_status"]["effective_core_updates"] == 2 and r2["portrait_status"]["portrait_due"] is False
    r3 = store.write_core_memory("# 核心记忆 v3\n" + ("第三个阶段新目标与创作方向演化B。" * 25))
    assert r3["portrait_status"]["effective_core_updates"] == 3 and r3["portrait_status"]["portrait_due"] is True
    print(f"防单次打爆 & 3 轮实质变化级联触发 PASS: {r3['portrait_status']['reasons']}")

    # 测试 5C：由第二个 AI（Claude Code）续写新一页 -> 生成独立快照、不覆盖 Gemini 快照、重置水位！
    p2 = store.write_portrait("# 第二页测试侧写\n不同 AI 看见的新侧面。", author="Claude Code", summary="跨平台视角续写")
    assert p2["portrait_status"]["portrait_due"] is False
    assert p2["portrait_status"]["snapshot_count"] == 2
    assert p2["portrait_status"]["last_portrait_author"] == "Claude Code"
    hist = store.read_portrait(include_history=True)["snapshots"]
    assert len(hist) == 2
    snap_read = store.read_portrait_snapshot(p1["snapshot_file"])
    assert "Gemini (Antigravity)" in snap_read["content"]
    # 安全校验：禁止路径穿越
    assert "error" in store.read_portrait_snapshot("../core_memory.md")
    print(f"多 AI 署名共写 + 不可变历史快照 + 防路径穿越 PASS ({len(hist)} 页)")

    print("\n=== 6. SessionStart 钩子实测（耗时 + 自动归档 + 绝不注入 portrait 正文） ===")
    # 再模拟触发 portrait_due 校验钩子只注入轻提示、不注入正文
    store.write_core_memory("# 核心记忆 A\n" + ("阶段甲内容" * 40))
    store.write_core_memory("# 核心记忆 B\n" + ("阶段乙内容" * 40))
    store.write_core_memory("# 核心记忆 C\n" + ("阶段丙内容" * 40))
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
    assert "睡眠整理水位提示" in injected and "成长镜像册更新提示" in injected
    assert "PORTRAIT_BODY_SECRET" not in injected, "portrait.md 正文严禁在开场自动注入！"
    assert len(store.list_memories(layer="archive")) == 1
    store.mark_sleep_completed()
    assert store.get_sleep_status(auto_prune=False)["sleep_due"] is False
    print("SessionStart 零正文污染 + 双水位轻提示 + 归档重置 PASS")

    print("\n=== 7. MCP Server 模块与 12 个工具注册校验 ===")
    import memory_mcp  # noqa: E402

    tools = list(memory_mcp.mcp._tool_manager._tools.keys())
    print(f"已注册 MCP 工具 ({len(tools)} 个): {tools}")
    for req in ("remember", "recall_memory", "sleep_consolidate", "read_portrait", "update_portrait", "read_portrait_snapshot"):
        assert req in tools

    shutil.rmtree(TMP_DATA, ignore_errors=True)
    print("\nALL v1.2.0 CHECKS PASSED!")


if __name__ == "__main__":
    main()
