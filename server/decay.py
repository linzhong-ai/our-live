"""
纯标准库实现的类艾宾浩斯遗忘、赫布强化与情感锚点加成计算模块。
特意不依赖 numpy / jieba / onnxruntime，保证 SessionStart 钩子在 <60ms 内极速完成。
"""

from __future__ import annotations

import math
from datetime import datetime, timezone


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def now_iso() -> str:
    return now_utc().isoformat()


def calc_stability_days(
    importance: int,
    access_count: int,
    base_days: float = 3.0,
    imp_factor: float = 0.8,
    acc_factor: float = 0.5,
    is_anchor: bool = False,
    anchor_mult: float = 1.6,
) -> float:
    """
    计算单条记忆的抗遗忘稳定度 S（等效半衰期天数）：
    - importance (1~5) 模拟杏仁核情绪/重要度加权
    - log1p(access_count) 模拟赫布反复提取强化（对数增长，防无限膨胀）
    - is_anchor (情感锚点) 额外拉长半衰期（默认 1.6 倍），让真诚闲聊与情感共鸣比普通工具记录更耐遗忘
    """
    clamped_imp = max(1, min(5, int(importance)))
    clamped_acc = max(0, int(access_count))
    mult = anchor_mult if is_anchor else 1.0
    return (
        base_days
        * (1.0 + imp_factor * clamped_imp)
        * (1.0 + acc_factor * math.log1p(clamped_acc))
        * mult
    )


def calc_retention_score(
    last_accessed_iso: str,
    importance: int,
    access_count: int,
    now: datetime | None = None,
    base_days: float = 3.0,
    imp_factor: float = 0.8,
    acc_factor: float = 0.5,
    is_anchor: bool = False,
    anchor_mult: float = 1.6,
    anchor_bonus: float = 0.08,
) -> float:
    """
    计算当前时刻的记忆保留分（范围 0.0 ~ 1.0）：
        R(t) = min(1.0, exp(-t / S) * (0.4 + 0.6 * (importance / 5)) + (anchor_bonus if is_anchor else 0))
    """
    ref_now = now or now_utc()
    last_dt = datetime.fromisoformat(last_accessed_iso)
    if last_dt.tzinfo is None:
        last_dt = last_dt.replace(tzinfo=timezone.utc)

    days_elapsed = max(0.0, (ref_now - last_dt).total_seconds() / 86400.0)
    clamped_imp = max(1, min(5, int(importance)))
    stability = calc_stability_days(
        clamped_imp,
        access_count,
        base_days,
        imp_factor,
        acc_factor,
        is_anchor=is_anchor,
        anchor_mult=anchor_mult,
    )

    recency_decay = math.exp(-days_elapsed / stability)
    importance_weight = 0.4 + 0.6 * (clamped_imp / 5.0)
    base_score = recency_decay * importance_weight
    if is_anchor and recency_decay > 0.05:
        base_score = min(1.0, base_score + anchor_bonus * recency_decay)
    return round(base_score, 4)
