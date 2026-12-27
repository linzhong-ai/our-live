"""混合检索引擎：ONNX 语义余弦相似度 + jieba BM25 词面匹配 × 艾宾浩斯遗忘保留分（支持跨 AI 联合检索）。"""

from __future__ import annotations

import logging
import math
import re
import warnings
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

warnings.filterwarnings("ignore", category=SyntaxWarning)
import jieba
import numpy as np

from config import (
    ACCESS_STABILITY_FACTOR,
    ANCHOR_CATEGORIES,
    ANCHOR_RETENTION_BONUS,
    ANCHOR_STABILITY_MULTIPLIER,
    BASE_STABILITY_DAYS,
    HYBRID_ALPHA,
    IMPORTANCE_STABILITY_FACTOR,
    RECALL_MIN_SCORE,
    SEMANTIC_NOISE_FLOOR,
    SEMANTIC_SATURATION_CEIL,
)
from decay import calc_retention_score
from embedder import LocalEmbedder
from store import MemoryRecord

# 静默 jieba 字典加载日志，避免污染 MCP stdout
jieba.setLogLevel(logging.WARNING)

_STOPWORDS = {
    "的", "了", "是", "在", "我", "你", "他", "她", "它", "们", "和", "与", "或",
    "就", "都", "也", "还", "很", "这", "那", "个", "一个", "什么", "怎么", "为什么",
    "吗", "呢", "吧", "啊", "呀", "哦", "嗯", "把", "被", "给", "对", "到", "上", "下",
    "a", "an", "the", "is", "are", "was", "were", "to", "of", "in", "on", "for", "and", "or",
}
_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]+|[a-z0-9_+#.-]+")


def tokenize(text: str) -> list[str]:
    """中英文混合分词，过滤标点与停用词。"""
    tokens: list[str] = []
    for raw in jieba.cut_for_search(text.lower()):
        cleaned = raw.strip()
        if not cleaned or cleaned in _STOPWORDS:
            continue
        if _TOKEN_RE.fullmatch(cleaned):
            # 过滤单字符无意义英文字母，保留单字中文关键词（如“猫”“茶”“书”）
            if len(cleaned) == 1 and cleaned.isascii() and not cleaned.isdigit():
                continue
            tokens.append(cleaned)
    return tokens


def compute_bm25_norm(query: str, docs: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """经典 Okapi BM25，并用 score/(score+2.0) 平滑归一化到 [0, 1)。"""
    n_docs = len(docs)
    if n_docs == 0:
        return []

    q_tokens = tokenize(query)
    if not q_tokens:
        return [0.0] * n_docs

    doc_tokens_list = [tokenize(d) for d in docs]
    avgdl = sum(len(t) for t in doc_tokens_list) / max(1, n_docs)

    df: Counter[str] = Counter()
    for tks in doc_tokens_list:
        for t in set(tks):
            df[t] += 1

    scores: list[float] = []
    for tks in doc_tokens_list:
        dl = len(tks)
        if dl == 0:
            scores.append(0.0)
            continue
        tf_map = Counter(tks)
        raw = 0.0
        for qt in q_tokens:
            tf = tf_map.get(qt, 0)
            if tf == 0:
                continue
            idf = math.log(1.0 + (n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
            denom = tf + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            raw += idf * (tf * (k1 + 1.0)) / denom
        scores.append(raw / (raw + 2.0))
    return scores


def normalize_semantic(
    raw_cos: float,
    floor: float = SEMANTIC_NOISE_FLOOR,
    ceil: float = SEMANTIC_SATURATION_CEIL,
) -> float:
    """将中文向量余弦底噪截断归零，并将真实语义有效区间 [floor, ceil] 线性映射到 [0.0, 1.0]。"""
    if raw_cos <= floor:
        return 0.0
    return min(1.0, (raw_cos - floor) / max(1e-6, ceil - floor))


@dataclass
class RankedMemory:
    record: MemoryRecord
    final_score: float
    relevance: float
    raw_cosine: float
    semantic_norm: float
    bm25_norm: float
    retention: float
    agent_id: str = ""
    agent_name: str = ""
    is_self: bool = True


def rank_multi_agent_memories(
    query: str,
    query_vec: np.ndarray,
    tagged_records: list[tuple[str, str, bool, MemoryRecord]],
    now: datetime | None = None,
    min_score: float = RECALL_MIN_SCORE,
    top_k: int = 5,
) -> list[RankedMemory]:
    """
    跨 AI 联合混合排序：
      relevance   = alpha * semantic_norm + (1 - alpha) * bm25_norm + tag_bonus
      final_score = relevance * (0.55 + 0.45 * retention)
    每条候选保留其归属 AI 标识（agent_id / agent_name / is_self），清晰区分自身记忆与其他 AI 伙伴的只读记忆。
    """
    if not tagged_records:
        return []

    docs = [f"{r.content} {r.tags} {r.category}" for _, _, _, r in tagged_records]
    bm25_list = compute_bm25_norm(query, docs)
    q_lower = query.lower()

    ranked: list[RankedMemory] = []
    for (aid, aname, is_self, rec), bm25_n in zip(tagged_records, bm25_list):
        vec = LocalEmbedder.bytes_to_vec(rec.embedding)
        raw_cos = LocalEmbedder.cosine_similarity(query_vec, vec) if vec is not None else 0.0
        sem_n = normalize_semantic(raw_cos)

        tags = [t.strip().lower() for t in rec.tags.split(",") if t.strip()]
        tag_bonus = 0.12 if any(t in q_lower for t in tags) else 0.0

        relevance = min(1.0, HYBRID_ALPHA * sem_n + (1.0 - HYBRID_ALPHA) * bm25_n + tag_bonus)
        is_anchor = rec.category.lower() in ANCHOR_CATEGORIES
        retention = calc_retention_score(
            rec.last_accessed,
            rec.importance,
            rec.access_count,
            now=now,
            base_days=BASE_STABILITY_DAYS,
            imp_factor=IMPORTANCE_STABILITY_FACTOR,
            acc_factor=ACCESS_STABILITY_FACTOR,
            is_anchor=is_anchor,
            anchor_mult=ANCHOR_STABILITY_MULTIPLIER,
            anchor_bonus=ANCHOR_RETENTION_BONUS,
        )
        final_score = round(relevance * (0.55 + 0.45 * retention), 4)

        if final_score >= min_score and relevance >= 0.24:
            ranked.append(
                RankedMemory(
                    record=rec,
                    final_score=final_score,
                    relevance=round(relevance, 4),
                    raw_cosine=round(raw_cos, 4),
                    semantic_norm=round(sem_n, 4),
                    bm25_norm=round(bm25_n, 4),
                    retention=retention,
                    agent_id=aid,
                    agent_name=aname,
                    is_self=is_self,
                )
            )

    ranked.sort(key=lambda x: x.final_score, reverse=True)
    return ranked[:top_k]


def rank_memories(
    query: str,
    query_vec: np.ndarray,
    records: list[MemoryRecord],
    now: datetime | None = None,
    min_score: float = RECALL_MIN_SCORE,
    top_k: int = 5,
) -> list[RankedMemory]:
    """单库兼容入口，保持向后兼容。"""
    tagged = [("", "", True, r) for r in records]
    return rank_multi_agent_memories(
        query,
        query_vec,
        tagged,
        now=now,
        min_score=min_score,
        top_k=top_k,
    )
