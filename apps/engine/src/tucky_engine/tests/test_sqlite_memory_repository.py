"""SQLite 仓储最小闭环测试。"""

from __future__ import annotations

from pathlib import Path
import sqlite3
import tempfile
import unittest

from tucky_engine.domain.models import Memory, RouteCorrection
from tucky_engine.infrastructure.database import SQLiteConnectionFactory
from tucky_engine.infrastructure.sqlite_memory_repository import SQLiteMemoryRepository


class SQLiteMemoryRepositoryTest(unittest.TestCase):
    """覆盖 schema 初始化、最小写入和纠正闭环。"""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self._temp_dir.name) / "memory.db"
        self.repo = SQLiteMemoryRepository(SQLiteConnectionFactory(db_path))

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def test_schema_initialization_creates_core_tables(self) -> None:
        self.repo.init_schema()
        with self.repo._connection_factory.connect() as conn:  # 仅在测试里校验 schema。
            rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        table_names = {row["name"] for row in rows}
        self.assertTrue({"memories", "memory_topics", "route_corrections"}.issubset(table_names))

    def test_minimal_read_write_summary_correction_and_suggestions(self) -> None:
        self.repo.init_schema()
        interest_1 = self.repo.create_memory(
            Memory(
                source_type="text",
                title="AI 编码工具观察",
                content="AI 编码工具和 agent 编排正在改变工程实践。",
                topics=["技术主题"],
            )
        )
        self.repo.create_memory(
            Memory(
                source_type="text",
                title="Agent 工具链",
                content="围绕 agent 的工具链、上下文和编排方式值得继续跟进。",
                topics=["技术主题"],
            )
        )
        self.repo.create_memory(
            Memory(
                source_type="text",
                title="主题简报草稿",
                content="技术主题已经可以整理成一份简报，并提炼一个值得跟进的方向。",
                topics=["技术主题"],
            )
        )
        task_memory = self.repo.create_memory(
            Memory(
                source_type="text",
                title="项目例会",
                content="李明承诺周五前发方案，3月31日前完成报销。",
                topics=["项目推进"],
            )
        )

        loaded = self.repo.get_memory(interest_1.id or 0)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.source_type, "text")
        self.assertTrue(loaded.summary)
        self.assertTrue(loaded.working_text)
        self.assertIn(loaded.processing_mode, {"interest", "hybrid", "task"})

        topic_summaries = self.repo.list_topic_summaries(query="技术", limit=10)
        self.assertTrue(topic_summaries)
        self.assertEqual(topic_summaries[0].name, "技术主题")
        self.assertGreaterEqual(topic_summaries[0].count, 3)

        suggestions = self.repo.get_suggestions(limit=6)
        suggestion_kinds = {item.kind for item in suggestions}
        self.assertIn("topic_candidate", suggestion_kinds)
        self.assertTrue({"digest_candidate", "direction_candidate"} & suggestion_kinds)
        self.assertIn("deadline_reminder", suggestion_kinds)

        correction = self.repo.record_route_correction(
            RouteCorrection(
                memory_id=task_memory.id or 0,
                previous_processing_mode=task_memory.processing_mode,
                corrected_processing_mode="interest",
                previous_item_type=task_memory.item_type,
                corrected_item_type="参考资料",
                previous_route_reason=task_memory.route_reason,
                corrected_route_reason="用户手动改为兴趣型：这条内容更像技术资料，不是待办。",
                correction_reason="这条内容更像技术资料，不是待办。",
                corrected_summary="项目例会材料已按兴趣型重新归档。",
                corrected_working_text="项目例会材料\n主题：项目推进",
                source="user",
            )
        )
        self.assertIsNotNone(correction.id)

        updated = self.repo.get_memory(task_memory.id or 0)
        self.assertEqual(updated.processing_mode, "interest")
        self.assertEqual(updated.item_type, "参考资料")
        self.assertTrue(updated.user_override["last_route_correction"])

        history = self.repo.list_route_corrections(memory_id=task_memory.id, limit=10)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].corrected_processing_mode, "interest")


if __name__ == "__main__":
    unittest.main()
