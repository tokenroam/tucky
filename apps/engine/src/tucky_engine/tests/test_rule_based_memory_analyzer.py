"""规则路由与实体抽取测试。"""

from __future__ import annotations

import unittest

from tucky_engine.providers.rule_based_memory_analyzer import RuleBasedMemoryAnalyzer


class RuleBasedMemoryAnalyzerTest(unittest.TestCase):
    """验证规则路由、实体抽取和工作表征是否符合 MVP 目标。"""

    def setUp(self) -> None:
        self.analyzer = RuleBasedMemoryAnalyzer()

    def test_task_scenario_extracts_action_entities(self) -> None:
        result = self.analyzer.analyze(
            title="项目推进同步",
            source_type="text",
            content="李明承诺周五前发方案，预算 30万元，3月31日前完成报销和确认。",
        )

        self.assertEqual(result.processing_mode, "task")
        self.assertIn("承诺", result.route_reason)
        self.assertGreater(result.route_confidence, 0.6)
        self.assertEqual(result.item_type, "账单/报销")
        self.assertIn("待推进事项", result.summary)
        self.assertIn("工作表征", result.working_text)
        self.assertIn("事务信号", result.working_text)
        self.assertIn("金额: 30万元", result.key_fields)
        self.assertIn("日期: 3月31日", result.key_fields)

        entities = self._entity_map(result.entities)
        self.assertIn("date", entities)
        self.assertIn("money", entities)
        self.assertIn("commitment", entities)
        self.assertIn("person", entities)
        self.assertEqual(entities["person"].value, "李明")

    def test_interest_scenario_builds_topic_summary(self) -> None:
        result = self.analyzer.analyze(
            title="AI coding agent 观察",
            source_type="video",
            content="这期访谈视频主要在聊 AI coding agent、工具调用和产品方向，适合继续整理成主题简报。",
        )

        self.assertEqual(result.processing_mode, "interest")
        self.assertIn("主题信号", result.route_reason)
        self.assertGreater(result.route_confidence, 0.6)
        self.assertEqual(result.item_type, "参考资料")
        self.assertIn("主题摘要", result.summary)
        self.assertIn("主题信号", result.working_text)
        self.assertIn("处理模式: interest", result.key_fields)

        entities = self._entity_map(result.entities)
        self.assertNotIn("money", entities)
        self.assertNotIn("date", entities)

    def test_hybrid_scenario_keeps_task_and_topic_signals(self) -> None:
        result = self.analyzer.analyze(
            title="客户方案和技术材料",
            source_type="pdf",
            content="客户要求 3月31日前确认方案，同时这份材料也在讨论 Agent 产品路线和主题简报。",
        )

        self.assertEqual(result.processing_mode, "hybrid")
        self.assertIn("混合型", result.route_reason)
        self.assertGreater(result.route_confidence, 0.6)
        self.assertEqual(result.item_type, "项目素材")
        self.assertIn("同时包含事务与主题线索", result.summary)
        self.assertIn("事务信号", result.working_text)
        self.assertIn("主题信号", result.working_text)
        self.assertIn("来源类型: pdf", result.key_fields)

        entities = self._entity_map(result.entities)
        self.assertIn("commitment", entities)
        self.assertIn("date", entities)

    def _entity_map(self, entities):
        return {entity.entity_type: entity for entity in entities}


if __name__ == "__main__":
    unittest.main()
