"""规则路由 + 工作表征。

这是一层薄决策器，输入只有文本、标题和来源类型，输出则是稳定协议。
它不依赖 API、数据库或 UI，后续如果切到 LLM/Agent，只要替换这一层即可。
"""

from __future__ import annotations

from typing import Optional

from tucky_engine.providers.contracts import MemoryAnalyzer
from tucky_engine.providers.rule_analysis_signals import (
    ExtractedEntity,
    RuleAnalysis,
    RuleSignalExtractor,
)


class RuleBasedMemoryAnalyzer(MemoryAnalyzer):
    """基于显式规则的记忆分析器。"""

    def __init__(self, signals: Optional[RuleSignalExtractor] = None) -> None:
        self._signals = signals or RuleSignalExtractor()

    def analyze(
        self,
        *,
        content: str,
        title: Optional[str] = None,
        source_type: str = "text",
    ) -> RuleAnalysis:
        normalized_content = self._signals.normalize_text(content)
        normalized_title = self._signals.normalize_text(title or "")
        context = self._signals.build_context(normalized_title, normalized_content)
        entities = self._signals.extract_entities(context)
        task_score = self._score_task(context, entities, source_type)
        interest_score = self._score_interest(context, entities, source_type)
        processing_mode = self._select_mode(task_score, interest_score, source_type)
        route_reason = self._build_route_reason(processing_mode, task_score, interest_score, entities, source_type)
        route_confidence = self._build_confidence(processing_mode, task_score, interest_score)
        item_type = self._build_item_type(processing_mode, context, entities, source_type)
        summary = self._build_summary(processing_mode, context, entities)
        working_text = self._build_working_text(processing_mode, title, summary, entities, context)
        key_fields = self._build_key_fields(processing_mode, entities, source_type, task_score, interest_score)

        return RuleAnalysis(
            processing_mode=processing_mode,
            route_reason=route_reason,
            route_confidence=route_confidence,
            item_type=item_type,
            summary=summary,
            working_text=working_text,
            key_fields=key_fields,
            entities=entities,
        )

    def _score_task(self, context: str, entities: list[ExtractedEntity], source_type: str) -> float:
        score = self._signals.count_hits(context, self._signals.task_keywords) * 1.2
        score += sum(1.0 for entity in entities if entity.entity_type in {"date", "money", "commitment", "person"})
        if source_type in {"image", "pdf", "audio", "video"}:
            score += 0.6
        return score

    def _score_interest(self, context: str, entities: list[ExtractedEntity], source_type: str) -> float:
        score = self._signals.count_hits(context, self._signals.interest_keywords) * 1.1
        score += sum(0.4 for entity in entities if entity.entity_type in {"topic", "subject"})
        if source_type in {"audio", "video", "web_clip"}:
            score += 0.8
        return score

    def _select_mode(self, task_score: float, interest_score: float, source_type: str) -> str:
        gap = abs(task_score - interest_score)
        if task_score >= 2.8 and interest_score >= 2.4:
            return "hybrid"
        if gap < 1.0 and max(task_score, interest_score) >= 2.0:
            return "hybrid"
        if task_score > interest_score:
            return "task"
        if interest_score > task_score:
            return "interest"
        if source_type in {"audio", "video", "web_clip"}:
            return "interest"
        return "task"

    def _build_route_reason(
        self,
        processing_mode: str,
        task_score: float,
        interest_score: float,
        entities: list[ExtractedEntity],
        source_type: str,
    ) -> str:
        signals = self._signals.describe_entity_signals(entities)
        source_hint = f"来源类型为 {source_type}"
        if processing_mode == "task":
            return f"{source_hint}，且命中 {signals or '事务信号'}，因此先按任务型处理。"
        if processing_mode == "interest":
            return f"{source_hint}，且命中 {signals or '主题信号'}，因此先按兴趣型处理。"
        return (
            f"{source_hint}，事务信号分数 {task_score:.1f} 与主题信号分数 {interest_score:.1f} 都比较明显，"
            "因此先按混合型处理。"
        )

    def _build_confidence(self, processing_mode: str, task_score: float, interest_score: float) -> float:
        if processing_mode == "hybrid":
            confidence = 0.65 + min(task_score, interest_score) * 0.04
        else:
            margin = abs(task_score - interest_score)
            confidence = 0.58 + min(margin, 5.0) * 0.07
        return round(min(confidence, 0.95), 2)

    def _build_item_type(
        self,
        processing_mode: str,
        context: str,
        entities: list[ExtractedEntity],
        source_type: str,
    ) -> str:
        if self._signals.contains(context, {"报销", "付款", "发票", "收据", "账单"}):
            return "账单/报销"
        if self._signals.contains(context, {"预约", "复查", "出行", "行程", "门诊"}):
            return "行程/预约"
        if self._signals.contains(context, {"合同", "凭证", "证明", "截图", "票据"}):
            return "凭证/证明"
        if processing_mode == "interest":
            if self._signals.contains(context, {"新闻", "热点", "时事"}):
                return "新闻动态"
            if self._signals.contains(context, {"观点", "分析", "评论"}):
                return "观点/分析"
            return "参考资料"
        if processing_mode == "hybrid":
            return "项目素材" if source_type in {"image", "pdf", "audio", "video"} else "决策材料"
        if self._signals.contains(context, {"项目", "方案", "会议", "客户", "交付"}):
            return "项目素材"
        if any(entity.entity_type == "money" for entity in entities):
            return "账单/报销"
        return "待办"

    def _build_summary(
        self,
        processing_mode: str,
        context: str,
        entities: list[ExtractedEntity],
    ) -> str:
        if processing_mode == "task":
            highlights = self._signals.pick_entity_values(entities, {"person", "date", "money", "commitment"}, limit=3)
            if highlights:
                return f"这条内容更像待推进事项，关键点包括{self._signals.join_items(highlights)}。"
            return "这条内容更像待推进事项，适合继续追踪行动项。"
        if processing_mode == "interest":
            topic = self._signals.extract_topic_hint(context)
            if topic:
                return f"这条内容主要围绕 {topic} 展开，适合继续压缩成主题摘要。"
            return "这条内容更像可持续跟踪的兴趣材料，适合继续归纳观点。"
        task_hint = self._signals.pick_entity_values(entities, {"person", "date", "money"}, limit=2)
        topic = self._signals.extract_topic_hint(context)
        parts: list[str] = []
        if task_hint:
            parts.append(f"事务信号有{self._signals.join_items(task_hint)}")
        if topic:
            parts.append(f"主题信号有{topic}")
        if parts:
            return "这条内容同时包含事务与主题线索，" + "，".join(parts) + "。"
        return "这条内容同时包含任务与主题信息，适合按混合型继续处理。"

    def _build_working_text(
        self,
        processing_mode: str,
        title: Optional[str],
        summary: str,
        entities: list[ExtractedEntity],
        context: str,
    ) -> str:
        lines = ["工作表征", f"处理模式: {processing_mode}"]
        if title:
            lines.append(f"标题: {title}")
        lines.append(f"摘要: {summary}")
        task_signals = self._signals.pick_entity_values(entities, {"person", "date", "money", "commitment"}, limit=4)
        if task_signals:
            lines.append(f"事务信号: {self._signals.join_items(task_signals)}")
        topic_hint = self._signals.extract_topic_hint(context)
        if topic_hint:
            lines.append(f"主题信号: {topic_hint}")
        for entity in entities[:4]:
            lines.append(f"{entity.entity_type}: {entity.value}")
        return "\n".join(lines)

    def _build_key_fields(
        self,
        processing_mode: str,
        entities: list[ExtractedEntity],
        source_type: str,
        task_score: float,
        interest_score: float,
    ) -> list[str]:
        fields = [f"处理模式: {processing_mode}", f"来源类型: {source_type}"]
        for entity in entities:
            if entity.entity_type == "date":
                fields.append(f"日期: {entity.value}")
            elif entity.entity_type == "money":
                fields.append(f"金额: {entity.value}")
            elif entity.entity_type == "person":
                fields.append(f"负责人/人名: {entity.value}")
            elif entity.entity_type == "commitment":
                fields.append(f"承诺: {entity.value}")
        fields.append(f"事务分: {task_score:.1f}")
        fields.append(f"主题分: {interest_score:.1f}")
        seen: set[str] = set()
        unique_fields: list[str] = []
        for field in fields:
            if field in seen:
                continue
            seen.add(field)
            unique_fields.append(field)
        return unique_fields[:6]
