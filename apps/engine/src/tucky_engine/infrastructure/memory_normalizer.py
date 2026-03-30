"""记忆归一化规则。

这一层负责把一条原始 memory 压成可持久化的业务字段：
摘要、工作表征、路由模式、分类、原因和置信度。
"""

from __future__ import annotations

import re
from typing import Iterable

from tucky_engine.domain.models import Memory

_DATE_PATTERNS = (
    r"\d{4}[-/]\d{1,2}[-/]\d{1,2}",
    r"\d{1,2}月\d{1,2}日",
    r"周[一二三四五六日天]",
    r"下周",
    r"月底",
    r"明天",
    r"后天",
    r"今晚",
    r"周五前",
)
_MONEY_PATTERN = r"\d+(?:\.\d+)?(?:万|元|块|USD|RMB)?"
_PERSON_PATTERN = re.compile(r"(?:负责人|联系人|承诺|发给|交给|联系|由)\s*[:：]?\s*([\u4e00-\u9fff]{2,3})")
_TASK_WORDS = {"待办", "提醒", "截止", "交付", "承诺", "负责", "付款", "报销", "发给", "提交", "方案", "预约", "复查", "会议"}
_INTEREST_WORDS = {"文章", "公众号", "视频", "访谈", "播客", "研究", "技术", "ai", "agent", "观点", "分析", "主题", "趋势", "简报"}


def normalize_memory(memory: Memory) -> Memory:
    """补齐 Memory 的持久化字段。"""

    text = _memory_text(memory)
    entities = extract_entities(text)
    processing_mode = memory.processing_mode.strip() or infer_processing_mode(memory, entities)
    item_type = memory.item_type.strip() or infer_item_type(memory, entities, processing_mode)
    summary = memory.summary.strip() or build_summary(memory.title, text)
    working_text = memory.working_text.strip() or build_working_text(summary, memory, entities, processing_mode)
    route_reason = memory.route_reason.strip() or build_route_reason(memory, entities, processing_mode, item_type)
    route_confidence = memory.route_confidence or infer_route_confidence(memory, entities, processing_mode)
    memory.summary = summary
    memory.working_text = working_text
    memory.item_type = item_type
    memory.processing_mode = processing_mode
    memory.route_reason = route_reason
    memory.route_confidence = route_confidence
    memory.status = memory.status.strip() or "active"
    memory.user_override.setdefault("planner_version", "rule-v1")
    memory.user_override.setdefault("detected_entities", entities)
    return memory


def extract_entities(text: str) -> dict[str, list[str]]:
    """抽取轻量实体，供路由和建议两边复用。"""

    normalized = text.replace("\n", " ")
    dates = _collect_matches(normalized, _DATE_PATTERNS)
    money = _collect_matches(normalized, [_MONEY_PATTERN])
    people = _unique([match.group(1) for match in _PERSON_PATTERN.finditer(normalized)])
    promises = _collect_keywords(normalized, ("承诺", "负责", "交付", "提交", "发给", "提醒", "付款", "报销"))
    return {"dates": dates, "money": money, "people": people, "promises": promises}


def infer_processing_mode(memory: Memory, entities: dict[str, list[str]]) -> str:
    """按事务 / 兴趣 / 混合三路给出可解释判断。"""

    task_score = _score_text(memory, entities, _TASK_WORDS, entities_bonus=True)
    interest_score = _score_text(memory, entities, _INTEREST_WORDS, entities_bonus=False)
    source_hint = memory.source_type.lower()
    if task_score >= interest_score + 2 and task_score >= 3:
        return "task"
    if interest_score >= task_score + 2 and interest_score >= 3:
        return "interest"
    if task_score > 0 and interest_score > 0:
        return "hybrid"
    if source_hint in {"pdf", "image", "audio", "video"}:
        return "interest" if interest_score >= task_score and interest_score > 0 else "hybrid"
    if task_score > 0:
        return "task"
    if interest_score > 0:
        return "interest"
    return "hybrid"


def infer_item_type(memory: Memory, entities: dict[str, list[str]], processing_mode: str) -> str:
    """把处理模式再压成用户可读的业务分类。"""

    text = _memory_text(memory).lower()
    if processing_mode == "task":
        if entities["money"] or any(keyword in text for keyword in ("发票", "报销", "付款", "账单")):
            return "账单/报销"
        if entities["dates"] and any(keyword in text for keyword in ("预约", "复查", "行程", "见面", "会议")):
            return "行程/预约"
        if any(keyword in text for keyword in ("方案", "需求", "决策", "会议", "负责人", "承诺")):
            return "项目素材"
        return "待办"
    if processing_mode == "interest":
        if any(keyword in text for keyword in ("新闻", "热点", "资讯", "发布")):
            return "新闻动态"
        if any(keyword in text for keyword in ("观点", "分析", "评论", "对比")):
            return "观点/分析"
        if any(keyword in text for keyword in ("灵感", "想法", "idea", "启发")):
            return "灵感/想法"
        return "参考资料"
    if any(keyword in text for keyword in ("项目", "方案", "客户", "需求", "会议")):
        return "项目素材"
    return "决策材料"


def build_summary(title: str, text: str, limit: int = 84) -> str:
    """生成可读的一句话摘要。"""

    combined = " ".join(part.strip() for part in (title, text) if part.strip())
    normalized = re.sub(r"\s+", " ", combined).strip()
    if len(normalized) <= limit:
        return normalized
    return f"{normalized[: limit - 1].rstrip('，。;；,')}…"


def build_working_text(
    summary: str,
    memory: Memory,
    entities: dict[str, list[str]],
    processing_mode: str,
) -> str:
    """组装默认工作表征。"""

    fields = _build_key_fields(entities, memory.topics)
    if processing_mode == "task":
        return "\n".join(part for part in [summary, "；".join(fields)] if part)
    if processing_mode == "interest":
        topic_line = f"主题：{' / '.join(memory.topics[:3])}" if memory.topics else ""
        return "\n".join(part for part in [summary, topic_line] if part)
    combined = [summary, "；".join(fields)]
    if memory.topics:
        combined.append(f"主题：{' / '.join(memory.topics[:3])}")
    return "\n".join(part for part in combined if part)


def build_route_reason(
    memory: Memory,
    entities: dict[str, list[str]],
    processing_mode: str,
    item_type: str,
) -> str:
    """给出可解释的路由原因。"""

    if processing_mode == "task":
        return f"检测到事务信号 {_join_preview(_task_signals(entities, memory), 3)}，因此先按事务型处理，分类为 {item_type}。"
    if processing_mode == "interest":
        return f"检测到主题/内容信号 {_join_preview(_interest_signals(memory), 3)}，因此先按兴趣型处理，分类为 {item_type}。"
    return f"内容同时包含事务推进与主题跟踪信号，因此先按混合型处理，分类为 {item_type}。"


def infer_route_confidence(
    memory: Memory,
    entities: dict[str, list[str]],
    processing_mode: str,
) -> float:
    """给一个稳定、可理解的置信度区间。"""

    task_score = _score_text(memory, entities, _TASK_WORDS, entities_bonus=True)
    interest_score = _score_text(memory, entities, _INTEREST_WORDS, entities_bonus=False)
    base = 0.52
    if processing_mode == "task":
        base += min(0.3, task_score * 0.05)
    elif processing_mode == "interest":
        base += min(0.25, interest_score * 0.05)
    else:
        base += 0.08
    return round(min(base, 0.95), 2)


def _score_text(
    memory: Memory,
    entities: dict[str, list[str]],
    keywords: set[str],
    *,
    entities_bonus: bool,
) -> int:
    text = _memory_text(memory).lower()
    score = sum(1 for keyword in keywords if keyword.lower() in text)
    if entities_bonus:
        score += len(entities["dates"]) * 2
        score += len(entities["money"]) * 2
        score += len(entities["promises"])
        score += len(entities["people"])
    return score


def _build_key_fields(entities: dict[str, list[str]], topics: list[str]) -> list[str]:
    fields: list[str] = []
    if entities["dates"]:
        fields.append(f"时间：{'、'.join(entities['dates'][:2])}")
    if entities["money"]:
        fields.append(f"金额：{'、'.join(entities['money'][:2])}")
    if entities["people"]:
        fields.append(f"人物：{'、'.join(entities['people'][:2])}")
    if entities["promises"]:
        fields.append(f"承诺：{'、'.join(entities['promises'][:2])}")
    if topics:
        fields.append(f"主题：{' / '.join(topics[:2])}")
    return fields


def _task_signals(entities: dict[str, list[str]], memory: Memory) -> list[str]:
    return _unique(entities["dates"] + entities["money"] + entities["promises"] + _collect_keywords(_memory_text(memory), _TASK_WORDS))


def _interest_signals(memory: Memory) -> list[str]:
    return _collect_keywords(_memory_text(memory), _INTEREST_WORDS)


def _collect_matches(text: str, patterns: Iterable[str]) -> list[str]:
    matches: list[str] = []
    for pattern in patterns:
        for match in re.findall(pattern, text):
            if isinstance(match, tuple):
                match = match[0]
            if match:
                matches.append(str(match))
    return _unique(matches)


def _collect_keywords(text: str, keywords: Iterable[str]) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in keywords if keyword.lower() in lowered]


def _memory_text(memory: Memory) -> str:
    return " ".join(part for part in [memory.title, memory.content, memory.summary, memory.working_text] if part).strip()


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
