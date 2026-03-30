"""定义 HTTP 接口请求与响应模型。

这里同时兼容两类协议模型：
1. 当前 MVP 使用的 `/health` 与 `/v1/**` 接口；
2. 仓库里并行出现的 `/api/**` 结构体定义。
这样可以避免不同分支中的导入在整合前直接失效。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """健康检查响应。"""

    status: str = Field(description="当前服务状态。")
    name: Optional[str] = Field(default=None, description="可选服务名。")
    db_path: Optional[str] = Field(default=None, description="可选数据库路径。")


class TextIngestRequest(BaseModel):
    """文本投喂请求。"""

    title: Optional[str] = Field(default=None, description="可选标题。")
    content: str = Field(min_length=1, description="待投喂文本内容。")
    metadata: Optional[dict[str, Any]] = Field(default=None, description="扩展元数据。")


class FileIngestRequest(BaseModel):
    """文件投喂占位请求。"""

    file_name: str = Field(min_length=1, description="文件名。")
    content_type: Optional[str] = Field(default=None, description="文件 MIME 类型。")
    note: Optional[str] = Field(default=None, description="文件说明。")
    metadata: Optional[dict[str, Any]] = Field(default=None, description="扩展元数据。")


class RouteCorrectionRequest(BaseModel):
    """人工纠正路由请求。"""

    processing_mode: str = Field(description="期望改成的处理模式。")
    correction_reason: str = Field(min_length=1, description="人工纠正原因。")


class MemorySummaryResponse(BaseModel):
    """MVP 列表项响应。"""

    id: int
    source_type: str
    title: str
    preview: str
    topics: list[str]
    created_at: datetime


class MemoryDetailResponse(BaseModel):
    """MVP 详情响应。"""

    id: int
    source_type: str
    title: str
    content: str
    metadata: dict[str, Any]
    topics: list[str]
    created_at: datetime
    updated_at: datetime


class TopicResponse(BaseModel):
    """主题响应。

    当前同时兼容两种输出：
    1. MVP 只需要 `name/count`；
    2. 并行分支保留 `id/topic_mode/summary/created_at`。
    """

    name: str
    count: int = Field(default=0)
    id: Optional[str] = None
    topic_mode: Optional[str] = None
    summary: Optional[str] = None
    created_at: Optional[str] = None


class InsightEvidenceResponse(BaseModel):
    """并行分支使用的 evidence 结构。"""

    memory_id: str
    summary: str


class InsightResponse(BaseModel):
    """洞察响应。

    MVP 使用 `title/summary/evidence_memory_ids`；
    并行分支保留更详细的 `body/evidence/topic_id`。
    """

    title: str
    summary: Optional[str] = None
    evidence_memory_ids: list[int] = Field(default_factory=list)
    id: Optional[str] = None
    topic_id: Optional[str] = None
    insight_type: Optional[str] = None
    body: Optional[str] = None
    evidence: list[InsightEvidenceResponse] = Field(default_factory=list)
    created_at: Optional[str] = None


class MemoryResponse(BaseModel):
    """并行分支使用的单条记忆响应。"""

    id: str
    raw_asset_id: str
    title: str
    summary: str
    content_text: str
    working_text: str
    item_type: str
    processing_mode: str
    route_reason: str
    route_confidence: float
    topic_name: str
    created_at: str
    source_kind: str
    status: str = Field(default="active")
    user_override: dict[str, Any] = Field(default_factory=dict)
    key_fields: list[str] = Field(default_factory=list)
    entities: list[dict[str, Any]] = Field(default_factory=list)


class MemoryListResponse(BaseModel):
    """并行分支使用的记忆列表响应。"""

    items: list[MemoryResponse]


class SearchResultResponse(BaseModel):
    """并行分支使用的搜索结果项。"""

    memory: MemoryResponse
    match_reason: str
    highlight: str


class SearchResponse(BaseModel):
    """并行分支使用的搜索响应。"""

    items: list[SearchResultResponse]


class TopicListResponse(BaseModel):
    """并行分支使用的主题列表响应。"""

    items: list[TopicResponse]


class InsightListResponse(BaseModel):
    """并行分支使用的洞察列表响应。"""

    items: list[InsightResponse]


class RouteCorrectionResponse(BaseModel):
    """人工纠正路由响应。"""

    memory_id: int
    previous_processing_mode: str
    corrected_processing_mode: str
    previous_item_type: str
    corrected_item_type: str
    previous_route_reason: str
    corrected_route_reason: str
    correction_reason: str
    corrected_summary: str
    corrected_working_text: str
    source: str
    created_at: Optional[str] = None
