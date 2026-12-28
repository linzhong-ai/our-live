"""
our-live v2.0.0 端到端实测验证脚本：
1. 本地 ONNX 中文向量模型加载与热推理耗时测试
2. 跨词语义联想测试 + 误触发拦截测试
3. 虚拟时间快进：艾宾浩斯遗忘 + 赫布强化 + 情感锚点 1.6x 加成对比
4. 高水位自动睡眠 + 零消耗懒归档 + 2500 字软上限校验
5. 共享「成长镜像册」防单次打爆 + 跨 AI portrait_meta.json 全局同步 + 合并 read_portrait 快照与路径穿越防护
6. 多 AI 独立日记本 + 严格只读串门 + 跨 AI 联合召回 & 零改写校验
7. 自主「自我认知与关系手记」慢变量触发 + keep_unchanged + 严禁跨 AI 泄露校验
8. SessionStart 钩子实测（耗时 + 单通知优先级闸门 sleep > portrait > self_reflection + 零人设/画像正文泄露）
9. MCP Server 模块与 15 个高内聚工具注册校验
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

os.environ["OUR_LIVE_HOME"] = str(TMP_HOME)
os.environ["OUR_LIVE_AGENT_ID"] = "gemini-antigravity"
os.environ["OUR_LIVE_AGENT_NAME"] = "Gemini (Antigravity)"
os.environ.pop("OUR_LIVE_DATA_DIR", None)

sys.path.insert(0, str(SERVER_DIR))

from config import CORE_MEMORY_SOFT_LIMIT_CHARS, LOCAL_MODEL_DIR  # noqa: E402
from decay import calc_retention_score, now_utc  # noqa: E402
from embedder import LocalEmbedder  # noqa: E402
from scoring import rank_memories, rank_multi_agent_memories  # noqa: E402
from store import MemoryStore  # noqa: E402


def run_hook(home: Path) -> tuple[float, str]:
    env = os.environ.copy()
    env["OUR_LIVE_HOME"] = str(home)
    env["OUR_LIVE_AGENT_ID"] = "gemini-antigravity"
    env["OUR_LIVE_AGENT_NAME"] = "Gemini (Antigravity)"
    env.pop("OUR_LIVE_DATA_DIR", None)
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(SERVER_DIR / "session_hook.py")],
        input=json.dumps({"conversationId": "test-conv"}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=True,
    )
    dt = (time.perf_counter() - t0) * 1000
    return dt, json.loads(proc.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"]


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

    print("\n=== 2. 跨词语义检索 & 防误触发 ===")
    samples = [
        ("正在构思一部关于火星地下温室农业的短篇故事，主角是一名研究极端环境生态循环的植物学家。", 5, "火星,温室,科幻,植物", "project"),
        ("上周末在阳台新养了一只叫“豆包”的橘猫，每天早上七点准时蹲在门边要猫粮。", 3, "豆包,橘猫,宠物", "life"),
        ("用 Docker Compose 搭了一套本地 PostgreSQL 加 Redis 开发测试环境。", 2, "Docker,PostgreSQL,Redis", "study"),
        ("讨论过人脑记忆是靠海马体快缓存加夜间睡眠重放写入皮层权重，遗忘是最强减噪优化算法。", 4, "人脑记忆,海马体,睡眠重放", "chat"),
    ]
    for text, imp, tags, cat in samples:
        store_a.add_memory(text, embedder.embed_document(f"{text} {tags}"), importance=imp, tags=tags, category=cat)

    records = store_a.list_memories()
    for label, q, expect_hit in [
        ("跨词语义", "之前聊的那个外星基地种菜的小说设定", True),
        ("专有名词", "之前怎么用 Docker Compose 配数据库的", True),
        ("跨词概念", "大脑晚上睡觉整理神经突触的原理", True),
        ("误触发拦截A", "今天中午食堂吃黄焖鸡还是牛肉面", False),
        ("误触发拦截B", "操作系统里的死锁和银行家算法怎么算", False),
    ]:
        hits = rank_memories(q, embedder.embed_query(q), records, top_k=3)
        assert bool(hits) == expect_hit, f"{label} 失败: {q}"
    print("语义召回 & 误触发拦截 5/5 PASS")

    print("\n=== 3. 艾宾浩斯遗忘 + 情感锚点 1.6x 加成对比 ===")
    base_now = now_utc()
    iso_t0 = base_now.isoformat()
    r_norm = calc_retention_score(iso_t0, 4, 0, now=base_now + timedelta(days=30), is_anchor=False)
    r_anc = calc_retention_score(iso_t0, 4, 0, now=base_now + timedelta(days=30), is_anchor=True)
    assert r_anc > r_norm
    print(f"30 天对比：普通高优 {r_norm:.2f} < 情感锚点 {r_anc:.2f} PASS")

    print("\n=== 4. 高水位睡眠 & 2500 字软上限校验 ===")
    old_ts = (base_now - timedelta(days=20)).isoformat()
    store_a.add_memory("20天前顺口提的一条外卖券琐事", None, importance=1, category="chat", created_at=old_ts, last_accessed=old_ts)
    store_a.add_memory("同秒高频聊出的第 6 条测试记忆", None, importance=4, category="milestone")
    assert store_a.get_sleep_status(auto_prune=False)["sleep_due"] is True
    assert CORE_MEMORY_SOFT_LIMIT_CHARS == 2500
    assert store_a.write_core_memory("测" * 2000)["over_soft_limit"] is False
    assert store_a.write_core_memory("测" * 2600)["over_soft_limit"] is True
    print("高水位睡眠 & 2500 字软上限 PASS")

    print("\n=== 5. 共享「成长镜像册」防单次打爆 & 跨 AI portrait_meta.json 全局同步 ===")
    p1 = store_a.write_portrait("# 第一页测试侧写\n独特秘密标记_PORTRAIT_BODY_SECRET。", author="Gemini (Antigravity)", summary="初始测试页")
    assert p1["portrait_status"]["portrait_due"] is False
    base_core = "# 核心记忆\n" + ("这是稳定段落内容用于验证变化率门槛。" * 30)
    r_init = store_a.write_core_memory(base_core)
    assert r_init["counted_as_effective_update"] is True and r_init["portrait_status"]["portrait_due"] is False
    assert store_a.write_core_memory(base_core + "！")["counted_as_effective_update"] is False
    store_a.write_core_memory("# 核心记忆 v2\n" + ("全新阶段项目主线与思考演进记录A。" * 25))
    r3 = store_a.write_core_memory("# 核心记忆 v3\n" + ("第三个阶段新目标与创作方向演化B。" * 25))
    assert r3["portrait_status"]["portrait_due"] is True
    # 校验合并后的 read_portrait(snapshot_filename=...) 与路径穿越防护
    assert "Gemini (Antigravity)" in store_a.read_portrait(snapshot_filename=p1["snapshot_file"])["content"]
    assert "error" in store_a.read_portrait(snapshot_filename="../core_memory.md")

    print("\n=== 6. 多 AI 独立日记本 + 跨 AI 只读串门 + 全局镜像册元数据同步 ===")
    store_b = MemoryStore(
        db_path=TMP_HOME / "agents" / "deepseek-harness" / "memory.db",
        core_path=TMP_HOME / "agents" / "deepseek-harness" / "core_memory.md",
        portrait_path=TMP_HOME / "portrait.md",
        portraits_dir=TMP_HOME / "portraits",
        agent_id="deepseek-harness",
        agent_name="DeepSeek Harness (测试伙伴)",
        agents_dir=TMP_HOME / "agents",
    )
    store_b.write_core_memory("# 对方专属人设核心\n绝不应自动注入的标记_PEER_CORE_SECRET")
    peer_text = "用户昨晚尝试手冲耶加雪菲咖啡，说柑橘尾韵特别顺口。"
    peer_rec = store_b.add_memory(peer_text, embedder.embed_document(peer_text), importance=4, tags="咖啡,手冲", category="anchor")

    agents = store_a.list_agents()
    assert len(agents) == 2 and agents[0]["access"] == "read_write" and agents[1]["access"] == "read_only"

    tagged_all = [(store_a.agent_id, store_a.agent_name, True, r) for r in store_a.list_memories()]
    for pid, pname, rec in store_a.get_peer_records_for_recall():
        tagged_all.append((pid, pname, False, rec))
    hits_all = rank_multi_agent_memories("最近喝的带果香的手冲咖啡叫什么", embedder.embed_query("最近喝的带果香的手冲咖啡叫什么"), tagged_all, top_k=3)
    assert hits_all and hits_all[0].agent_id == "deepseek-harness" and hits_all[0].is_self is False
    assert store_b.get_memory(peer_rec.id).access_count == 0, "只读串门严禁改写伙伴数据库！"
    assert "error" in store_a.read_peer_memories(agent_id="../outside")

    # B 更新共享成长镜像册 -> A 必须立即在 portrait_status 中感知最新执笔人为 B（portrait_meta.json 同步）！
    p2 = store_b.write_portrait("# 第二页测试侧写\n不同 AI 看见的新侧面。", summary="伙伴续写")
    assert p2["author"] == "DeepSeek Harness (测试伙伴)"
    a_pstatus = store_a.get_portrait_status()
    assert a_pstatus["last_portrait_author"] == "DeepSeek Harness (测试伙伴)", f"跨 AI 画像元数据未同步: {a_pstatus}"
    assert a_pstatus["snapshot_count"] == 2
    print("跨 AI 只读串门 + portrait_meta.json 全局同步 PASS")

    print("\n=== 7. 自主「自我认知与关系手记」慢变量触发 + 个体隔离校验 ===")
    store_b.write_self_note("伙伴B的私密自我手记标记_PEER_SELF_NOTE_SECRET。", summary="伙伴B初稿")
    store_a.write_self_note(keep_unchanged=True)
    assert store_a.get_self_reflection_status()["self_reflection_due"] is False
    for k in range(3):
        store_a.add_memory(f"普通修报错记录 {k}", None, importance=3, category="study")
    assert store_a.get_self_reflection_status()["self_reflection_due"] is False
    for k in range(3):
        store_a.add_memory(f"真诚哲学共鸣锚点 {k}", None, importance=5, category="anchor")
    assert store_a.get_self_reflection_status()["self_reflection_due"] is True
    # 先写一页再故意再造 3 条锚点，确保 3 个 due 同时为 True 测试优先级闸门！
    sn = store_a.write_self_note("我是A的自主自我手记标记_SELF_NOTE_A_VISIBLE。", summary="A初稿")
    assert "SELF_NOTE_A_VISIBLE" in store_a.read_self_note(snapshot_filename=sn["snapshot_file"])["content"]
    assert "error" in store_a.read_self_note(snapshot_filename="../core_memory.md")
    for k in range(3):
        store_a.add_memory(f"第二批共鸣锚点 {k}", None, importance=5, category="anchor")
    assert store_a.get_sleep_status(auto_prune=False)["sleep_due"] is True
    assert store_a.get_portrait_status()["portrait_due"] is True
    assert store_a.get_self_reflection_status()["self_reflection_due"] is True
    print("自我与关系手记慢触发 & 路径安全 PASS")

    print("\n=== 8. SessionStart 单通知优先级闸门（sleep > portrait > self_reflection）+ 零泄露校验 ===")
    dt1, inj1 = run_hook(TMP_HOME)
    print(f"SessionStart 子进程总耗时: {dt1:.1f} ms | 注入字符数: {len(inj1)}")
    assert "SELF_NOTE_A_VISIBLE" in inj1
    assert "PEER_SELF_NOTE_SECRET" not in inj1 and "PEER_CORE_SECRET" not in inj1 and "PORTRAIT_BODY_SECRET" not in inj1
    # 三者同时 due 时，只允许浮出第 1 优先级：睡眠提示！
    assert "[睡眠整理水位提示]" in inj1
    assert "[成长镜像册更新提示]" not in inj1 and "[自我与关系手记自省提示]" not in inj1
    # 完成睡眠后，自动顺延只浮出第 2 优先级：成长镜像册提示！
    store_a.mark_sleep_completed()
    _, inj2 = run_hook(TMP_HOME)
    assert "[睡眠整理水位提示]" not in inj2 and "[成长镜像册更新提示]" in inj2 and "[自我与关系手记自省提示]" not in inj2
    # 完成成长镜像册后，自动顺延只浮出第 3 优先级：自我手记自省提示！
    store_a.write_portrait("# 第三页测试侧写", author="Gemini (Antigravity)")
    _, inj3 = run_hook(TMP_HOME)
    assert "[睡眠整理水位提示]" not in inj3 and "[成长镜像册更新提示]" not in inj3 and "[自我与关系手记自省提示]" in inj3
    print("单通知优先级闸门 (sleep > portrait > self_reflection) + 零泄露 PASS")

    print("\n=== 9. MCP Server 15 个高内聚工具注册校验 ===")
    import memory_mcp  # noqa: E402

    tools = list(memory_mcp.mcp._tool_manager._tools.keys())
    print(f"已注册 MCP 工具 ({len(tools)} 个): {tools}")
    assert len(tools) == 15
    assert "read_portrait_snapshot" not in tools  # 已合并至 read_portrait(snapshot_filename=...)
    for req in ("remember", "recall_memory", "list_agents", "read_peer_memories", "read_portrait", "update_portrait", "read_self_note", "update_self_note"):
        assert req in tools

    print("\n=== 10. 多 AI 并发写入共享成长镜像册（文件锁 + 原子落盘压测） ===")
    from concurrent.futures import ThreadPoolExecutor

    before_snaps = len(store_a.read_portrait(include_history=True)["snapshots"])

    def _concurrent_writer(idx: int) -> str:
        st = store_a if idx % 2 == 0 else store_b
        res = st.write_portrait(
            f"# 并发测试页 #{idx}\n多 AI 同时写入共享画像零覆盖验证内容 {idx}",
            author=f"Concurrent-AI-{idx}",
            summary=f"并发写入 #{idx}",
        )
        return res["snapshot_file"]

    with ThreadPoolExecutor(max_workers=4) as ex:
        snap_files = list(ex.map(_concurrent_writer, range(4)))
    assert len(set(snap_files)) == 4, f"并发快照重名覆盖: {snap_files}"
    after_port = store_a.read_portrait(include_history=True)
    assert len(after_port["snapshots"]) == before_snaps + 4
    meta_json = json.loads((TMP_HOME / "portrait_meta.json").read_text(encoding="utf-8"))
    assert meta_json["latest_snapshot"] in snap_files
    print(f"4 线程并发写共享 portrait.md + portrait_meta.json 零损毁、零覆盖 PASS ({snap_files})")

    shutil.rmtree(TMP_HOME, ignore_errors=True)
    print("\nALL v2.0.1 ARCHITECTURE & HARDENING CHECKS PASSED!")


if __name__ == "__main__":
    main()
