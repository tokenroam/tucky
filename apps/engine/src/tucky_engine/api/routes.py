"""路由层。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, FastAPI, File, HTTPException, Query, UploadFile

from tucky_engine.api.mappers import build_api_insights, build_api_topics, to_memory_response, to_search_item
from tucky_engine.api.schemas import (
    FileIngestRequest,
    HealthResponse,
    InsightResponse,
    InsightListResponse,
    MemoryDetailResponse,
    MemoryListResponse,
    MemoryResponse,
    MemorySummaryResponse,
    RouteCorrectionRequest,
    RouteCorrectionResponse,
    SearchResponse,
    SearchResultResponse,
    TextIngestRequest,
    TopicListResponse,
    TopicResponse,
)
from tucky_engine.domain.models import Memory
from tucky_engine.infrastructure.bootstrap import AppContainer


def create_router(container: AppContainer) -> APIRouter:
    """创建带依赖的路由。"""
    router = APIRouter()
    service = container.memory_service

    @router.get("/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok", db_path=str(container.settings.db_path))

    @router.get("/api/health", response_model=HealthResponse, tags=["system"])
    def api_health() -> HealthResponse:
        return HealthResponse(status="ok", name="tucky-engine", db_path=str(container.settings.db_path))

    @router.post(
        "/v1/ingestions/text",
        response_model=MemoryDetailResponse,
        tags=["ingestions"],
    )
    def ingest_text(payload: TextIngestRequest) -> MemoryDetailResponse:
        memory = service.ingest_text(
            title=payload.title,
            content=payload.content,
            metadata=payload.metadata,
        )
        return _to_detail(memory)

    @router.post("/api/ingest/text", response_model=MemoryResponse, tags=["ingestions"])
    def api_ingest_text(payload: TextIngestRequest) -> MemoryResponse:
        memory = service.ingest_text(
            title=payload.title,
            content=payload.content,
            metadata=payload.metadata,
        )
        return MemoryResponse.model_validate(to_memory_response(memory))

    @router.post(
        "/v1/ingestions/file",
        response_model=MemoryDetailResponse,
        tags=["ingestions"],
    )
    def ingest_file_placeholder(payload: FileIngestRequest) -> MemoryDetailResponse:
        memory = service.ingest_file_placeholder(
            file_name=payload.file_name,
            content_type=payload.content_type,
            note=payload.note,
            metadata=payload.metadata,
        )
        return _to_detail(memory)

    @router.post("/api/ingest/file", response_model=MemoryResponse, tags=["ingestions"])
    async def api_ingest_file(file: UploadFile = File(...)) -> MemoryResponse:
        payload = await file.read()
        memory = service.ingest_file(
            file_name=file.filename or "unknown.bin",
            payload=payload,
            content_type=file.content_type,
            metadata={"uploaded_via": "multipart"},
        )
        return MemoryResponse.model_validate(to_memory_response(memory))

    @router.get("/v1/memories", response_model=list[MemorySummaryResponse], tags=["memories"])
    def list_memories(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> list[MemorySummaryResponse]:
        memories = service.list_memories(limit=limit, offset=offset)
        return [_to_summary(memory) for memory in memories]

    @router.get("/api/memories", response_model=MemoryListResponse, tags=["memories"])
    def api_list_memories(limit: int = Query(default=20, ge=1, le=100)) -> MemoryListResponse:
        memories = service.list_memories(limit=limit, offset=0)
        return MemoryListResponse(items=[MemoryResponse.model_validate(to_memory_response(memory)) for memory in memories])

    @router.get(
        "/v1/memories/{memory_id}",
        response_model=MemoryDetailResponse,
        tags=["memories"],
    )
    def get_memory(memory_id: int) -> MemoryDetailResponse:
        memory = service.get_memory(memory_id)
        if memory is None:
            raise HTTPException(status_code=404, detail="memory not found")
        return _to_detail(memory)

    @router.get("/api/memories/{memory_id}", response_model=MemoryResponse, tags=["memories"])
    def api_get_memory(memory_id: int) -> MemoryResponse:
        memory = service.get_memory(memory_id)
        if memory is None:
            raise HTTPException(status_code=404, detail="memory not found")
        return MemoryResponse.model_validate(to_memory_response(memory))

    @router.post(
        "/api/memories/{memory_id}/route-correction",
        response_model=RouteCorrectionResponse,
        tags=["memories"],
    )
    def api_correct_memory_route(
        memory_id: int,
        payload: RouteCorrectionRequest,
    ) -> RouteCorrectionResponse:
        try:
            correction = service.correct_route(
                memory_id=memory_id,
                corrected_processing_mode=payload.processing_mode,
                correction_reason=payload.correction_reason,
            )
        except ValueError as error:
            message = str(error)
            status_code = 404 if "not found" in message else 400
            raise HTTPException(status_code=status_code, detail=message) from error
        return _to_route_correction(correction)

    @router.get("/v1/search", response_model=list[MemorySummaryResponse], tags=["search"])
    def search_memories(
        query: str = Query(min_length=1, description="关键词"),
        mode: Optional[str] = Query(default=None, description="可选处理模式"),
        source_type: Optional[str] = Query(default=None, description="可选来源类型"),
        limit: int = Query(default=20, ge=1, le=100),
    ) -> list[MemorySummaryResponse]:
        memories = service.search_memories(
            query=query,
            limit=limit,
            processing_mode=mode,
            source_type=source_type,
        )
        return [_to_summary(memory) for memory in memories]

    @router.get("/api/search", response_model=SearchResponse, tags=["search"])
    def api_search_memories(
        q: str = Query(min_length=1, description="关键词"),
        mode: Optional[str] = Query(default=None, description="可选处理模式"),
        source_type: Optional[str] = Query(default=None, description="可选来源类型"),
        limit: int = Query(default=20, ge=1, le=100),
    ) -> SearchResponse:
        memories = service.search_memories(
            query=q,
            limit=limit,
            processing_mode=mode,
            source_type=source_type,
        )
        return SearchResponse(
            items=[
                SearchResultResponse.model_validate(to_search_item(memory, query=q))
                for memory in memories
            ]
        )

    @router.get("/v1/topics", response_model=list[TopicResponse], tags=["topics"])
    def list_topics(
        query: Optional[str] = Query(default=None, description="可选过滤词"),
        limit: int = Query(default=20, ge=1, le=100),
    ) -> list[TopicResponse]:
        return [
            TopicResponse(name=item.name, count=item.count)
            for item in service.query_topics(query=query, limit=limit)
        ]

    @router.get("/api/topics", response_model=TopicListResponse, tags=["topics"])
    def api_list_topics(
        q: Optional[str] = Query(default=None, description="可选过滤词"),
        limit: int = Query(default=20, ge=1, le=100),
    ) -> TopicListResponse:
        topics = service.query_topic_summaries(query=q, limit=limit)
        return TopicListResponse(items=[TopicResponse.model_validate(item) for item in build_api_topics(topics)])

    @router.get("/v1/insights", response_model=list[InsightResponse], tags=["insights"])
    def list_insights(
        query: Optional[str] = Query(default=None, description="可选过滤词"),
        limit: int = Query(default=10, ge=1, le=50),
    ) -> list[InsightResponse]:
        return [
            InsightResponse(
                title=item.title,
                summary=item.summary,
                evidence_memory_ids=item.evidence_memory_ids,
            )
            for item in service.query_insights(query=query, limit=limit)
        ]

    @router.get("/api/insights", response_model=InsightListResponse, tags=["insights"])
    def api_list_insights(
        q: Optional[str] = Query(default=None, description="可选过滤词"),
        limit: int = Query(default=10, ge=1, le=50),
    ) -> InsightListResponse:
        insights = service.query_insights(query=q, limit=limit)
        return InsightListResponse(items=[InsightResponse.model_validate(item) for item in build_api_insights(insights)])

    return router


def register_routes(app: FastAPI, container: AppContainer) -> None:
    """注册所有路由。"""
    app.include_router(create_router(container))


def _to_summary(memory: Memory) -> MemorySummaryResponse:
    preview = memory.content.replace("\n", " ").strip()[:100]
    return MemorySummaryResponse(
        id=memory.id or 0,
        source_type=memory.source_type,
        title=memory.title,
        preview=preview,
        topics=memory.topics,
        created_at=memory.created_at,
    )


def _to_detail(memory: Memory) -> MemoryDetailResponse:
    return MemoryDetailResponse(
        id=memory.id or 0,
        source_type=memory.source_type,
        title=memory.title,
        content=memory.content,
        metadata=memory.metadata,
        topics=memory.topics,
        created_at=memory.created_at,
        updated_at=memory.updated_at,
    )


def _to_route_correction(correction) -> RouteCorrectionResponse:
    return RouteCorrectionResponse(
        memory_id=correction.memory_id,
        previous_processing_mode=correction.previous_processing_mode,
        corrected_processing_mode=correction.corrected_processing_mode,
        previous_item_type=correction.previous_item_type,
        corrected_item_type=correction.corrected_item_type,
        previous_route_reason=correction.previous_route_reason,
        corrected_route_reason=correction.corrected_route_reason,
        correction_reason=correction.correction_reason,
        corrected_summary=correction.corrected_summary,
        corrected_working_text=correction.corrected_working_text,
        source=correction.source,
        created_at=correction.created_at.isoformat() if correction.created_at else None,
    )
