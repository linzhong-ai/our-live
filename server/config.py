"""our-live 插件全局配置与核心算法参数（v1.2.0）。"""

from __future__ import annotations

import os
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("OUR_LIVE_DATA_DIR", str(PLUGIN_ROOT / "data")))
CORE_MEMORY_PATH = DATA_DIR / "core_memory.md"
DB_PATH = DATA_DIR / "memory.db"
PORTRAIT_PATH = DATA_DIR / "portrait.md"
PORTRAITS_DIR = DATA_DIR / "portraits"
LOCAL_MODEL_DIR = Path(
    os.environ.get("OUR_LIVE_MODEL_DIR", str(PLUGIN_ROOT / "data" / "bge-small-zh-v1.5"))
)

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
SESSION_TOP_K = 6                  # 每次新对话自动注入的鲜活海马体条数上限

# --- 混合检索（ONNX 语义向量 + jieba BM25）参数 ---
HYBRID_ALPHA = 0.75                # 语义相似度权重（1 - alpha 为 BM25 词面权重）
SEMANTIC_NOISE_FLOOR = 0.45        # 中文向量底噪截断线（过滤无关句子的余弦底噪）
SEMANTIC_SATURATION_CEIL = 0.78    # 跨句语义真实饱和上限（将 [0.45, 0.78] 拉伸至 [0, 1]）
RECALL_MIN_SCORE = 0.24            # 最终混合相关度硬截断线（防止误触发串台）
DUPLICATE_SIM_THRESHOLD = 0.90     # 写入去重阈值（极度相似记忆自动原地合并）

# --- 晋升、纯高水位自动睡眠（无死板时间锁）与核心记忆软上限 ---
PROMOTE_MIN_IMPORTANCE = 4
PROMOTE_MIN_ACCESS = 3
# 软上限放宽至 2500 字（不截断内容，仅作精炼提醒；设为 0 可关闭提醒）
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
