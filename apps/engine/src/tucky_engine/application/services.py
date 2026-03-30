"""应用服务。

这里负责拼装业务流程，不直接关心 Web 框架和 SQL 细节。
"""

from __future__ import annotations

from typing import Any, Optional

from tucky_engine.application.route_correction_builder import build_route_correction
from tucky_engine.domain.models import Insight, Memory, RouteCorrection, Suggestion, TopicStat, TopicSummary
from tucky_engine.domain.repositories import MemoryRepository
from tucky_engine.providers.contracts import FileExtractor, InsightAnalyzer, MemoryAnalyzer, TopicAnalyzer


class MemoryService:
    """围绕 memory 的核心应用服务。"""

    def __init__(
        self,
        repository: MemoryRepository,
        topic_analyzer: TopicAnalyzer,
        insight_analyzer: InsightAnalyzer,
        memory_analyzer: MemoryAnalyzer,
        file_extractor: FileExtractor,
        default_topic_limit: int,
        default_insight_limit: int,
    ) -> None:
        self._repository = repository
        self._topic_analyzer = topic_analyzer
        self._insight_analyzer = insight_analyzer
        self._memory_analyzer = memory_analyzer
        self._file_extractor = file_extractor
        self._default_topic_limit = default_topic_limit
        self._default_insight_limit = default_insight_limit

    def initialize(self) -> None:
        """确保底层存储结构可用。"""
        self._repository.init_schema()

    def ingest_text(
        self,
        content: str,
        title: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Memory:
        """文本投喂会直接抽取 topic 并落库。"""
        normalized = content.strip()
        safe_title = (title or normalized[:24] or "未命名文本").strip()
        memory = self._build_memory(
            source_type="text",
            title=safe_title,
            content=normalized,
            metadata=metadata,
        )
        return self._repository.create_memory(memory)

    def ingest_file(
        self,
        file_name: str,
        payload: bytes,
        content_type: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Memory:
        """文件投喂会先走统一抽取协议，再进入正常入库。"""

        extracted = self._file_extractor.extract(
            file_name=file_name,
            content_type=content_type,
            payload=payload,
        )
        merged_metadata = dict(metadata or {})
        merged_metadata.update(extracted.metadata)
        memory = self._build_memory(
            source_type=extracted.source_type,
            title=extracted.title,
            content=extracted.content,
            metadata=merged_metadata,
        )
        return self._repository.create_memory(memory)

    def ingest_file_placeholder(
        self,
        file_name: str,
        content_type: Optional[str] = None,
        note: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Memory:
        """兼容旧的 JSON 占位接口。

        这里故意维持“通用文件占位”的旧语义：
        - `source_type` 保持为 `file`
        - 明确告诉调用方：文件已接收，但尚未进入真实二进制抽取链路

        真正的文件类型识别与抽取，交给新的 multipart 接口 `ingest_file`。
        """

        merged_note = (note or "").strip()
        merged_metadata = dict(metadata or {})
        merged_metadata["legacy_placeholder_api"] = True
        merged_metadata.update(
            {
                "placeholder": True,
                "file_name": file_name,
                "content_type": content_type,
                "note": merged_note,
            }
        )
        content = (
            f"系统已接收文件 {file_name}，当前通过旧版占位接口完成入库。"
            f"{' 备注：' + merged_note if merged_note else ''}"
        )
        memory = self._build_memory(
            source_type="file",
            title=file_name,
            content=content,
            metadata=merged_metadata,
        )
        return self._repository.create_memory(memory)

    def list_memories(self, limit: int = 20, offset: int = 0) -> list[Memory]:
        """基础列表查询。"""
        return self._repository.list_memories(limit=limit, offset=offset)

    def get_memory(self, memory_id: int) -> Optional[Memory]:
        """详情查询。"""
        return self._repository.get_memory(memory_id)

    def search_memories(
        self,
        query: str,
        limit: int = 20,
        processing_mode: Optional[str] = None,
        source_type: Optional[str] = None,
    ) -> list[Memory]:
        """基础搜索。"""
        return self._repository.search_memories(
            query=query.strip(),
            limit=limit,
            processing_mode=self._normalize_search_filter(processing_mode),
            source_type=self._normalize_search_filter(source_type),
        )

    def query_topics(
        self,
        query: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[TopicStat]:
        """topic 聚合查询。"""
        safe_limit = limit or self._default_topic_limit
        return self._repository.list_topic_stats(query=query, limit=safe_limit)

    def query_topic_summaries(
        self,
        query: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[TopicSummary]:
        """返回更适合建议生成的 topic 视图。"""
        safe_limit = limit or self._default_topic_limit
        return self._repository.list_topic_summaries(query=query, limit=safe_limit)

    def record_route_correction(self, correction: RouteCorrection) -> RouteCorrection:
        """写入一次路由纠正。"""
        return self._repository.record_route_correction(correction)

    def correct_route(
        self,
        memory_id: int,
        corrected_processing_mode: str,
        correction_reason: str,
    ) -> RouteCorrection:
        """对既有记忆执行人工路由纠正。"""

        memory = self._repository.get_memory(memory_id)
        if memory is None:
            raise ValueError(f"memory {memory_id} not found")
        correction = build_route_correction(
            memory=memory,
            corrected_processing_mode=corrected_processing_mode,
            correction_reason=correction_reason,
        )
        return self._repository.record_route_correction(correction)

    def list_route_corrections(
        self,
        memory_id: Optional[int] = None,
        limit: int = 50,
    ) -> list[RouteCorrection]:
        """读取路由纠正历史。"""
        return self._repository.list_route_corrections(memory_id=memory_id, limit=limit)

    def query_suggestions(self, query: Optional[str] = None, limit: Optional[int] = None) -> list[Suggestion]:
        """直接消费仓储层生成的建议链路。"""
        safe_limit = limit or self._default_insight_limit
        return self._repository.get_suggestions(query=query, limit=safe_limit)

    def query_insights(
        self,
        query: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[Insight]:
        """基于当前查询条件生成基础 insight。"""
        safe_limit = limit or self._default_insight_limit
        suggestions = self.query_suggestions(query=query, limit=safe_limit)
        if suggestions:
            return [
                Insight(
                    title=suggestion.title,
                    summary=suggestion.summary,
                    evidence_memory_ids=suggestion.evidence_memory_ids,
                )
                for suggestion in suggestions
            ]
        if query:
            memories = self._repository.search_memories(query=query, limit=max(safe_limit * 5, 5))
        else:
            memories = self._repository.list_memories(limit=max(safe_limit * 5, 5), offset=0)
        topic_stats = self._repository.list_topic_stats(query=query, limit=max(safe_limit * 3, 3))
        return self._insight_analyzer.build_insights(
            query=query,
            memories=memories,
            topic_stats=topic_stats,
            limit=safe_limit,
        )

    def _build_memory(
        self,
        *,
        source_type: str,
        title: str,
        content: str,
        metadata: Optional[dict[str, Any]],
    ) -> Memory:
        analysis = self._memory_analyzer.analyze(
            content=content,
            title=title,
            source_type=source_type,
        )
        topics = self._topic_analyzer.extract_topics(f"{analysis.working_text}\n{content}", limit=5)
        merged_metadata = dict(metadata or {})
        merged_metadata["key_fields"] = analysis.key_fields
        merged_metadata["entities"] = [self._serialize_entity(entity) for entity in analysis.entities]
        return Memory(
            source_type=source_type,
            title=title,
            content=content,
            metadata=merged_metadata,
            topics=topics,
            summary=analysis.summary,
            working_text=analysis.working_text,
            item_type=analysis.item_type,
            processing_mode=analysis.processing_mode,
            route_reason=analysis.route_reason,
            route_confidence=analysis.route_confidence,
        )

    def _serialize_entity(self, entity: Any) -> dict[str, Any]:
        return {
            "entity_type": entity.entity_type,
            "value": entity.value,
            "normalized_value": entity.normalized_value,
            "confidence": entity.confidence,
            "evidence": entity.evidence,
        }

    def _normalize_search_filter(self, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = value.strip().lower()
        return normalized or None
