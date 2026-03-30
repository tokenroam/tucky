"""把引擎内部对象映射成 `/api/**` 兼容响应。

这一层的目标不是创造新业务逻辑，而是把当前 MVP 的简化内核，
转换成桌面端和契约层更容易消费的结构。
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable

from tucky_engine.domain.models import Insight, Memory, TopicStat, TopicSummary


def to_processing_mode(memory: Memory) -> str:
    """根据来源与主题信号给出一个可解释的默认处理模式。"""

    topic_blob = " ".join(memory.topics).lower()
    if any(keyword in topic_blob for keyword in ("agent", "技术", "ai", "roadmap")):
        return "interest"
    if memory.source_type in {"file", "image", "pdf", "audio", "video"}:
        return "hybrid"
    return "task"


def to_item_type(memory: Memory) -> str:
    """给当前记忆补一个粗粒度业务分类。"""

    mode = to_processing_mode(memory)
    if mode == "interest":
        return "参考资料"
    if mode == "hybrid":
        return "项目素材"
    return "待办"


def to_topic_name(memory: Memory) -> str:
    """优先返回首个主题，没有则回退到未分类主题。"""

    return memory.topics[0] if memory.topics else "未分类主题"


def to_route_reason(memory: Memory) -> str:
    """生成当前版本的路由原因说明。"""

    mode = to_processing_mode(memory)
    if mode == "interest":
        return "这条内容更像值得持续跟踪和归纳的主题材料，因此先按兴趣型处理。"
    if mode == "hybrid":
        return "这条内容既像文件素材，也带有后续推进价值，因此先按混合型处理。"
    return "这条内容更像要继续推进的事项，因此先按事务型处理。"


def to_memory_response(memory: Memory) -> dict[str, object]:
    """把 Memory 映射成 `/api/memories/**` 兼容结构。"""

    topic_name = to_topic_name(memory)
    summary = memory.summary or _to_summary(memory.content)
    working_text = memory.working_text or summary
    item_type = memory.item_type or to_item_type(memory)
    processing_mode = memory.processing_mode or to_processing_mode(memory)
    route_reason = memory.route_reason or to_route_reason(memory)
    route_confidence = memory.route_confidence or 0.72
    return {
        "id": str(memory.id or 0),
        "raw_asset_id": f"raw-{memory.id or 0}",
        "title": memory.title,
        "summary": summary,
        "content_text": memory.content,
        "working_text": working_text,
        "item_type": item_type,
        "processing_mode": processing_mode,
        "route_reason": route_reason,
        "route_confidence": route_confidence,
        "topic_name": topic_name,
        "created_at": memory.created_at.isoformat() if memory.created_at else "",
        "source_kind": _to_source_kind(memory.source_type),
        "status": memory.status or "active",
        "user_override": memory.user_override,
        "key_fields": _metadata_list(memory.metadata, "key_fields"),
        "entities": _metadata_list(memory.metadata, "entities"),
    }


def to_search_item(memory: Memory, query: str) -> dict[str, object]:
    """把搜索命中映射成 `/api/search` 所需结构。"""

    return {
        "memory": to_memory_response(memory),
        "match_reason": f"查询“{query}”命中了标题、正文或主题。",
        "highlight": _to_summary(memory.working_text or memory.content, limit=120),
    }


def to_topic_response(topic: TopicStat | TopicSummary, index: int = 0) -> dict[str, object]:
    """把 topic 聚合结果映射成 `/api/topics` 兼容结构。"""

    topic_mode = getattr(topic, "topic_mode", "") or (
        "interest" if any(keyword in topic.name.lower() for keyword in ("agent", "ai", "技术")) else "task"
    )
    created_at = _iso_datetime(getattr(topic, "latest_created_at", None))
    return {
        "name": topic.name,
        "count": topic.count,
        "id": f"topic-{index}-{topic.name}",
        "topic_mode": topic_mode,
        "summary": f"主题“{topic.name}”当前已累计 {topic.count} 条相关记忆。",
        "created_at": created_at,
    }


def to_insight_response(insight: Insight, index: int = 0) -> dict[str, object]:
    """把 Insight 映射成 `/api/insights` 兼容结构。"""

    return {
        "title": insight.title,
        "summary": insight.summary,
        "evidence_memory_ids": insight.evidence_memory_ids,
        "id": f"insight-{index}",
        "topic_id": "",
        "insight_type": _infer_insight_type(insight.title),
        "body": insight.summary,
        "evidence": [
            {"memory_id": str(memory_id), "summary": f"来源记忆 {memory_id}"}
            for memory_id in insight.evidence_memory_ids
        ],
        "created_at": "",
    }


def build_api_topics(topics: Iterable[TopicStat | TopicSummary]) -> list[dict[str, object]]:
    """批量构造主题响应。"""

    return [to_topic_response(topic, index=index) for index, topic in enumerate(topics, start=1)]


def build_api_insights(insights: Iterable[Insight]) -> list[dict[str, object]]:
    """批量构造建议响应。"""

    return [to_insight_response(insight, index=index) for index, insight in enumerate(insights, start=1)]


def _to_summary(content: str, limit: int = 80) -> str:
    normalized = content.replace("\n", " ").strip()
    if len(normalized) <= limit:
        return normalized
    return f"{normalized[:limit].rstrip()}..."


def _to_source_kind(source_type: str) -> str:
    if source_type in {"text", "image", "pdf", "audio", "video", "web_clip"}:
        return source_type
    return "pdf" if source_type == "file" else "text"


def _infer_insight_type(title: str) -> str:
    normalized = title.lower()
    if "整理成主题" in title:
        return "project"
    if "主题" in title or "高频" in title:
        return "summary"
    if "截止" in title:
        return "deadline"
    if "承诺" in title or "推进" in title:
        return "commitment"
    if "方向" in title:
        return "direction"
    return "project"


def _metadata_list(metadata: dict[str, object], key: str) -> list[object]:
    value = metadata.get(key, [])
    return value if isinstance(value, list) else []


def _iso_datetime(value: object) -> str:
    return value.isoformat() if isinstance(value, datetime) else ""
