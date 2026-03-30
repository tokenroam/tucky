"""依赖装配。

为了保证层次清晰，FastAPI 路由只拿到应用服务，不直接 new 任何底层实现。
"""

from __future__ import annotations

from dataclasses import dataclass

from tucky_engine.application.services import MemoryService
from tucky_engine.config import Settings
from tucky_engine.infrastructure.database import SQLiteConnectionFactory
from tucky_engine.infrastructure.sqlite_memory_repository import SQLiteMemoryRepository
from tucky_engine.providers.audio_video_extractor import AudioVideoExtractor
from tucky_engine.providers.default_file_extractor import CompositeFileExtractor, FallbackFileExtractor
from tucky_engine.providers.image_pdf_extractor import ImagePdfExtractor
from tucky_engine.providers.local_analysis import LocalKeywordAnalyzer
from tucky_engine.providers.rule_based_memory_analyzer import RuleBasedMemoryAnalyzer


@dataclass(frozen=True)
class AppContainer:
    """应用容器。"""

    settings: Settings
    memory_service: MemoryService


def build_container(settings: Settings) -> AppContainer:
    """装配一个可运行的应用容器。"""
    connection_factory = SQLiteConnectionFactory(settings.db_path)
    repository = SQLiteMemoryRepository(connection_factory)
    keyword_analyzer = LocalKeywordAnalyzer()
    memory_analyzer = RuleBasedMemoryAnalyzer()
    # 文件抽取遵循“专用抽取器优先、兜底解释保底”的顺序。
    # 这样后续继续接 OCR/ASR 时，只需要往这里追加实现，不用改应用服务。
    file_extractor = CompositeFileExtractor(
        extractors=[
            ImagePdfExtractor(),
            AudioVideoExtractor(),
        ],
        fallback=FallbackFileExtractor(),
    )
    memory_service = MemoryService(
        repository=repository,
        topic_analyzer=keyword_analyzer,
        insight_analyzer=keyword_analyzer,
        memory_analyzer=memory_analyzer,
        file_extractor=file_extractor,
        default_topic_limit=settings.default_topic_limit,
        default_insight_limit=settings.default_insight_limit,
    )
    return AppContainer(settings=settings, memory_service=memory_service)
