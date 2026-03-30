"""规则驱动的主动建议生成器。"""

from __future__ import annotations

from collections import Counter
from typing import Iterable

from tucky_engine.domain.models import Memory, RouteCorrection, Suggestion, TopicSummary
from tucky_engine.infrastructure.memory_normalizer import extract_entities

_TASK_HINTS = {"待办", "提醒", "截止", "交付", "承诺", "负责", "付款", "报销", "发给", "提交", "方案", "会议"}


def build_suggestions(
    memories: list[Memory],
    topic_summaries: list[TopicSummary],
    corrections: list[RouteCorrection],
    limit: int = 6,
) -> list[Suggestion]:
    """把主题聚合、截止提醒和方向建议统一成一条消费链。"""

    suggestions: list[Suggestion] = []
    correction_index = _build_correction_index(corrections)

    for topic in topic_summaries:
        related_ids = _topic_memory_ids(topic.name, memories)
        if topic.count >= 3:
            suggestions.append(_build_topic_candidate(topic, related_ids, correction_index))
        if topic.count >= 3 and topic.topic_mode in {"interest", "hybrid"}:
            suggestions.append(_build_digest_candidate(topic, related_ids))
        if topic.count >= 5 and topic.topic_mode == "interest":
            suggestions.append(_build_direction_candidate(topic, related_ids))

    for memory in memories[: max(limit * 2, 4)]:
        if memory.id is None:
            continue
        reminder = _build_reminder(memory, correction_index)
        if reminder is not None:
            suggestions.append(reminder)

    unique: list[Suggestion] = []
    seen: set[tuple[str, str]] = set()
    for suggestion in sorted(suggestions, key=lambda item: (item.confidence, item.kind), reverse=True):
        key = (suggestion.kind, suggestion.title)
        if key in seen:
            continue
        seen.add(key)
        unique.append(suggestion)
        if len(unique) >= limit:
            break
    return unique


def _build_topic_candidate(
    topic: TopicSummary,
    evidence_ids: list[int],
    correction_index: dict[str, int],
) -> Suggestion:
    confidence = min(0.92, 0.55 + topic.count * 0.08 + _mode_bonus(topic.topic_mode))
    if sum(correction_index.get(str(memory_id), 0) for memory_id in evidence_ids):
        confidence = min(0.95, confidence + 0.05)
    return Suggestion(
        kind="topic_candidate",
        title=f"可以整理成主题：{topic.name}",
        summary=f"当前已有 {topic.count} 条材料围绕这个主题，适合先收拢成一个上下文容器。",
        evidence_memory_ids=evidence_ids[:3],
        topic_name=topic.name,
        action_label="整理成主题",
        confidence=round(confidence, 2),
    )


def _build_digest_candidate(topic: TopicSummary, evidence_ids: list[int]) -> Suggestion:
    return Suggestion(
        kind="digest_candidate",
        title=f"主题简报：{topic.name}",
        summary="这个主题已经积累到可以压缩成一页简报，便于快速回看最近变化。",
        evidence_memory_ids=evidence_ids[:3],
        topic_name=topic.name,
        action_label="生成简报",
        confidence=round(min(0.9, 0.6 + topic.count * 0.05), 2),
    )


def _build_direction_candidate(topic: TopicSummary, evidence_ids: list[int]) -> Suggestion:
    return Suggestion(
        kind="direction_candidate",
        title=f"值得跟进的方向：{topic.name}",
        summary="当前主题的材料已经足够形成一个继续跟进的方向或判断线索。",
        evidence_memory_ids=evidence_ids[:3],
        topic_name=topic.name,
        action_label="查看方向",
        confidence=round(min(0.88, 0.58 + topic.count * 0.04), 2),
    )


def _build_reminder(memory: Memory, correction_index: dict[str, int]) -> Suggestion | None:
    text = _memory_text(memory)
    entities = extract_entities(text)
    signals = _task_signals(entities, memory)
    if not signals:
        return None

    if entities["promises"]:
        kind = "deadline_reminder"
        title = f"承诺提醒：{memory.title}"
    elif entities["money"]:
        kind = "deadline_reminder"
        title = f"付款/报销提醒：{memory.title}"
    elif entities["dates"]:
        kind = "deadline_reminder"
        title = f"截止/承诺提醒：{memory.title}"
    else:
        kind = "todo_reminder"
        title = f"待办提醒：{memory.title}"

    summary = f"系统识别到 {_join_preview(signals, 3)}，建议先保留提醒线索并继续跟进。"
    if correction_index.get(str(memory.id), 0):
        summary += " 该条目已有用户纠正记录，建议同步复查。"
    return Suggestion(
        kind=kind,
        title=title,
        summary=summary,
        evidence_memory_ids=[memory.id] if memory.id is not None else [],
        topic_name=memory.topics[0] if memory.topics else None,
        action_label="先提醒我",
        confidence=round(min(0.94, 0.6 + len(signals) * 0.08), 2),
    )


def _build_correction_index(corrections: list[RouteCorrection]) -> dict[str, int]:
    index: Counter[str] = Counter()
    for correction in corrections:
        index[str(correction.memory_id)] += 1
    return dict(index)


def _topic_memory_ids(topic_name: str, memories: list[Memory]) -> list[int]:
    ids = [memory.id for memory in memories if memory.id is not None and topic_name in memory.topics]
    return [memory_id for memory_id in ids if memory_id is not None]


def _task_signals(entities: dict[str, list[str]], memory: Memory) -> list[str]:
    return _unique(entities["dates"] + entities["money"] + entities["promises"] + _collect_keywords(_memory_text(memory), _TASK_HINTS))


def _collect_keywords(text: str, keywords: Iterable[str]) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in keywords if keyword.lower() in lowered]


def _memory_text(memory: Memory) -> str:
    return " ".join(part for part in [memory.title, memory.content, memory.summary, memory.working_text] if part).strip()


def _mode_bonus(mode: str) -> float:
    if mode == "task":
        return 0.08
    if mode == "interest":
        return 0.1
    return 0.05


def _join_preview(values: Iterable[str], limit: int) -> str:
    unique_values = _unique(values)
    preview = unique_values[:limit]
    return "、".join(preview) if preview else "无明显信号"


def _unique(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        normalized = value.strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        ordered.append(normalized)
    return ordered
