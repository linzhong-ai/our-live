"""our-live 插件全局配置、多 AI 共享根目录与核心算法参数（v1.3.0）。"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
LOCAL_AGENT_FILE = PLUGIN_ROOT / "local_agent.json"


def _load_local_agent_config() -> dict:
    if not LOCAL_AGENT_FILE.exists():
        return {}
    try:
        data = json.loads(LOCAL_AGENT_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def sanitize_agent_id(raw: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z._-]+", "-", (raw or "").strip().lower()).strip("-._")
    return cleaned[:48] or "default"


_LOCAL_CFG = _load_local_agent_config()

# --- 多 AI 共享根目录（默认 ~/.our-live）与当前 AI 独立身份 ---
_ENV_HOME = os.environ.get("OUR_LIVE_HOME", "").strip()
_CFG_HOME = str(_LOCAL_CFG.get("our_live_home", "")).strip()
OUR_LIVE_HOME = Path(_ENV_HOME or _CFG_HOME or str(Path.home() / ".our-live")).expanduser()

_ENV_AGENT_ID = os.environ.get("OUR_LIVE_AGENT_ID", "").strip()
_CFG_AGENT_ID = str(_LOCAL_CFG.get("agent_id", "")).strip()
AGENT_ID = sanitize_agent_id(_ENV_AGENT_ID or _CFG_AGENT_ID or "default")

_ENV_AGENT_NAME = os.environ.get("OUR_LIVE_AGENT_NAME", "").strip()
_CFG_AGENT_NAME = str(_LOCAL_CFG.get("agent_name", "")).strip()
AGENT_NAME = _ENV_AGENT_NAME or _CFG_AGENT_NAME or AGENT_ID

# --- 数据目录解析（兼容显式 OUR_LIVE_DATA_DIR 与老版本自动兜底） ---
_ENV_DATA_DIR = os.environ.get("OUR_LIVE_DATA_DIR", "").strip()
_LEGACY_DATA_DIR = PLUGIN_ROOT / "data"

if _ENV_DATA_DIR:
    # 显式指定隔离数据目录（单目录模式或测试模式）
    DATA_DIR = Path(_ENV_DATA_DIR).expanduser()
    AGENTS_DIR: Path | None = (OUR_LIVE_HOME / "agents") if _ENV_HOME else None
    PORTRAIT_PATH = (OUR_LIVE_HOME / "portrait.md") if _ENV_HOME else (DATA_DIR / "portrait.md")
    PORTRAITS_DIR = (OUR_LIVE_HOME / "portraits") if _ENV_HOME else (DATA_DIR / "portraits")
elif (
    not _ENV_HOME
    and not _CFG_HOME
    and not _CFG_AGENT_ID
    and not (OUR_LIVE_HOME / "agents").exists()
    and (_LEGACY_DATA_DIR / "memory.db").exists()
):
    # 老用户仅覆盖代码未迁移时，自动兜底读取旧目录确保历史记忆不“失踪”
    DATA_DIR = _LEGACY_DATA_DIR
    AGENTS_DIR = None
    PORTRAIT_PATH = DATA_DIR / "portrait.md"
    PORTRAITS_DIR = DATA_DIR / "portraits"
else:
    # v1.3.0 默认多 AI 共享根目录模式：各 AI 在 agents/<agent_id>/ 独立读写，互相只读串门，共享成长镜像册
    AGENTS_DIR = OUR_LIVE_HOME / "agents"
    DATA_DIR = AGENTS_DIR / AGENT_ID
    PORTRAIT_PATH = OUR_LIVE_HOME / "portrait.md"
    PORTRAITS_DIR = OUR_LIVE_HOME / "portraits"

CORE_MEMORY_PATH = DATA_DIR / "core_memory.md"
DB_PATH = DATA_DIR / "memory.db"
AGENT_META_PATH = DATA_DIR / "agent.json"
SELF_NOTE_PATH = DATA_DIR / "self_note.md"
SELF_NOTES_DIR = DATA_DIR / "self_notes"

# --- 本地离线模型路径（优先环境变量 -> 全局共享 ~/.our-live/models -> 插件内置旧路径） ---
_ENV_MODEL_DIR = os.environ.get("OUR_LIVE_MODEL_DIR", "").strip()
_SHARED_MODEL_DIR = OUR_LIVE_HOME / "models" / "bge-small-zh-v1.5"
_LEGACY_MODEL_DIR = _LEGACY_DATA_DIR / "bge-small-zh-v1.5"

if _ENV_MODEL_DIR:
    LOCAL_MODEL_DIR = Path(_ENV_MODEL_DIR).expanduser()
elif (_SHARED_MODEL_DIR / "tokenizer.json").exists():
    LOCAL_MODEL_DIR = _SHARED_MODEL_DIR
elif (_LEGACY_MODEL_DIR / "tokenizer.json").exists():
    LOCAL_MODEL_DIR = _LEGACY_MODEL_DIR
else:
    LOCAL_MODEL_DIR = _SHARED_MODEL_DIR

# 本地 INT8 量化 ONNX 中文语义模型（纯 CPU 毫秒级推理，100% 离线零网络依赖）
EMBEDDING_MODEL = os.environ.get("OUR_LIVE_EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
# BGE 中文检索推荐查询前缀（仅用于 query 侧，文档侧不加）
BGE_QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："

# --- 类艾宾浩斯遗忘衰减 + 赫布强化 + 情感锚点加成参数 ---
BASE_STABILITY_DAYS = 3.0          # 基础稳定期（天）
IMPORTANCE_STABILITY_FACTOR = 0.8  # 杏仁核重要度（1~5）拉长半衰期的系数
ACCESS_STABILITY_FACTOR = 0.5      # 赫布反复回忆强化系数（配合 log1p 防爆炸）
ANCHOR_CATEGORIES = {"anchor", "resonance"}  # 情感锚点分类（真诚闲聊/价值观共鸣/核心约定）
ANCHOR_STABILITY_MULTIPLIER = float(os.environ.get("OUR_LIVE_ANCHOR_MULT", "1.6"))  # 情感锚点半衰期倍率
ANCHOR_RETENTION_BONUS = 0.08      # 情感锚点在鲜活排序中的柔和加权（上限封顶 1.0）
FORGET_THRESHOLD = 0.25            # 低于此保留分 -> 自动静默沉入冷库
SESSION_TOP_K = 6                  # 每次新对话自动注入的“自己”海马体条数上限
PEER_SESSION_TOP_K = int(os.environ.get("OUR_LIVE_PEER_SESSION_TOP_K", "3"))  # 开场注入其他 AI 伙伴只读近况条数（0 关闭）

# --- 混合检索（ONNX 语义向量 + jieba BM25）参数 ---
HYBRID_ALPHA = 0.75                # 语义相似度权重（1 - alpha 为 BM25 词面权重）
SEMANTIC_NOISE_FLOOR = 0.45        # 中文向量底噪截断线（过滤无关句子的余弦底噪）
SEMANTIC_SATURATION_CEIL = 0.78    # 跨句语义真实饱和上限（将 [0.45, 0.78] 拉伸至 [0, 1]）
RECALL_MIN_SCORE = 0.24            # 最终混合相关度硬截断线（防止误触发串台）
DUPLICATE_SIM_THRESHOLD = 0.90     # 写入去重阈值（极度相似记忆自动原地合并）

# --- 晋升、纯高水位自动睡眠（无死板时间锁）与核心记忆软上限 ---
PROMOTE_MIN_IMPORTANCE = 4
PROMOTE_MIN_ACCESS = 3
# 软上限 2500 字（不截断内容，仅作精炼提醒；设为 0 可关闭提醒）
CORE_MEMORY_SOFT_LIMIT_CHARS = int(os.environ.get("OUR_LIVE_CORE_SOFT_LIMIT", "2500"))

# 满足任意一条高水位条件即触发“建议睡眠整理”（无自然日历时间门槛，防堆积、零空跑）
SLEEP_WRITES_THRESHOLD = int(os.environ.get("OUR_LIVE_SLEEP_WRITES", "6"))
SLEEP_WORKING_HIGH_WATERMARK = int(os.environ.get("OUR_LIVE_SLEEP_HIGH_WATERMARK", "12"))
SLEEP_PROMOTE_THRESHOLD = int(os.environ.get("OUR_LIVE_SLEEP_PROMOTE", "3"))

# --- 多 AI 共写「成长镜像册（User Portrait）」级联触发参数（防单次大改打爆） ---
# 单次 update_core_memory 实质变化率 >= 8% 时最多计 +1 轮有效更新（绝不因一次重写触发画像）
PORTRAIT_MIN_CORE_CHANGE_RATIO = float(os.environ.get("OUR_LIVE_PORTRAIT_MIN_CHANGE_RATIO", "0.08"))
# 常规成长触发：累计 >= 3 轮有效深层记忆更新
PORTRAIT_CORE_UPDATES_THRESHOLD = int(os.environ.get("OUR_LIVE_PORTRAIT_CORE_UPDATES", "3"))
# 深度共鸣触发：累计 >= 4 条新情感锚点 且 至少经历 >= 1 轮有效深层记忆更新
PORTRAIT_ANCHORS_THRESHOLD = int(os.environ.get("OUR_LIVE_PORTRAIT_ANCHORS", "4"))

# --- AI 自主维护的「自我认知与关系手记（self_note.md）」极低频自省参数 ---
# 篇幅软上限（轻度开场注入，严控噪音与 Token 开销）
SELF_NOTE_SOFT_LIMIT_CHARS = int(os.environ.get("OUR_LIVE_SELF_NOTE_SOFT_LIMIT", "600"))
# 仅由真实情感锚点（category="anchor"）或成长镜像册更新驱动（写代码/修报错永不触发）
SELF_REFLECTION_ANCHORS_THRESHOLD = int(os.environ.get("OUR_LIVE_SELF_REFLECTION_ANCHORS", "3"))
# 是否在 SessionStart 开场轻度注入当前 AI 自己的 self_note.md（默认开启，设为 0 关闭；绝不向其他 AI 透传）
INJECT_SELF_NOTE_AT_START = os.environ.get("OUR_LIVE_INJECT_SELF_NOTE", "1").strip().lower() not in ("0", "false", "no")
