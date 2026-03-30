"""服务层直接消费建议链路的测试。"""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from tucky_engine.application.services import MemoryService
from tucky_engine.config import Settings
from tucky_engine.domain.models import Insight
from tucky_engine.infrastructure.database import SQLiteConnectionFactory
from tucky_engine.infrastructure.sqlite_memory_repository import SQLiteMemoryRepository
from tucky_engine.providers.contracts import FileExtractor, InsightAnalyzer, TopicAnalyzer
from tucky_engine.providers.default_file_extractor import FallbackFileExtractor
from tucky_engine.providers.rule_based_memory_analyzer import RuleBasedMemoryAnalyzer


class FixedAnalyzer(TopicAnalyzer, InsightAnalyzer):
    """给测试使用的稳定分析器。"""

    def extract_topics(self, text: str, limit: int = 5) -> list[str]:
        lowered = text.lower()
        if "agent" in lowered or "技术" in text:
            return ["技术主题"]
        return ["项目推进"]

    def build_insights(
        self,
        query,
        memories,
        topic_stats,
        limit,
    ) -> list[Insight]:
        return [Insight(title="测试洞察", summary="服务层仍可生成基础洞察。", evidence_memory_ids=[memory.id for memory in memories[:1] if memory.id is not None])]


class MemoryServiceSuggestionTest(unittest.TestCase):
    """验证服务层可以直接消费仓储层建议链路。"""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self._temp_dir.name) / "service.db"
        repo = SQLiteMemoryRepository(SQLiteConnectionFactory(db_path))
        self.service = MemoryService(
            repository=repo,
            topic_analyzer=FixedAnalyzer(),
            insight_analyzer=FixedAnalyzer(),
            memory_analyzer=RuleBasedMemoryAnalyzer(),
            file_extractor=FallbackFileExtractor(),
            default_topic_limit=10,
            default_insight_limit=10,
        )
        self.service.initialize()

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def test_query_suggestions_is_directly_consumable(self) -> None:
        self.service.ingest_text(content="AI 编码工具和 agent 编排正在改变工程实践。")
        self.service.ingest_text(content="围绕 agent 的工具链、上下文和编排方式值得继续跟进。")
        self.service.ingest_text(content="技术主题已经可以整理成一份简报，并提炼一个值得跟进的方向。")
        self.service.ingest_text(content="李明承诺周五前发方案，3月31日前完成报销。")

        suggestions = self.service.query_suggestions()
        kinds = {item.kind for item in suggestions}
        self.assertIn("topic_candidate", kinds)
        self.assertIn("deadline_reminder", kinds)
        self.assertTrue({"digest_candidate", "direction_candidate"} & kinds)


if __name__ == "__main__":
    unittest.main()
