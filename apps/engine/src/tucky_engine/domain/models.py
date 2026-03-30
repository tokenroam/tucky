"""领域模型定义。

领域层只描述业务对象，不关心 FastAPI、SQLite 或外部 SDK。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from typing import Optional


@dataclass
class Memory:
    """系统中的核心记忆对象。"""

    source_type: str
    title: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    topics: list[str] = field(default_factory=list)
    summary: str = ""
    working_text: str = ""
    item_type: str = ""
    processing_mode: str = ""
    route_reason: str = ""
    route_confidence: float = 0.0
    status: str = "active"
    user_override: dict[str, Any] = field(default_factory=dict)
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class TopicStat:
    """topic 聚合结果。"""

    name: str
    count: int


@dataclass
class TopicSummary:
    """更适合建议生成的 topic 聚合视图。"""

    name: str
    count: int
    topic_mode: str
    latest_memory_id: Optional[int] = None
    latest_created_at: Optional[datetime] = None


@dataclass
class Insight:
    """基础洞察卡片。"""

    title: str
    summary: str
    evidence_memory_ids: list[int] = field(default_factory=list)


@dataclass
class RouteCorrection:
    """用户纠正路由时写入的历史记录。"""

    memory_id: int
    previous_processing_mode: str
    corrected_processing_mode: str
    previous_item_type: str
    corrected_item_type: str
    previous_route_reason: str
    corrected_route_reason: str
    correction_reason: str
    corrected_summary: str = ""
    corrected_working_text: str = ""
    source: str = "user"
    id: Optional[int] = None
    created_at: Optional[datetime] = None


@dataclass
class Suggestion:
    """统一的主动建议结构。"""

    kind: str
    title: str
    summary: str
    evidence_memory_ids: list[int] = field(default_factory=list)
    topic_name: Optional[str] = None
    action_label: str = "查看"
    confidence: float = 0.0
