"""规则分析的实体与信号工具。

这一层只做纯文本信号提取，不决定最终处理模式。
把它单独拆出来，是为了让规则路由器保持很薄，也方便后续替换成更强的
NER、时间解析或主题抽取实现。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import re
from typing import Iterable

_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_-]{2,}")

_DATE_PATTERNS = [
    r"\d{4}-\d{1,2}-\d{1,2}",
    r"\d{4}/\d{1,2}/\d{1,2}",
    r"\d{4}年\d{1,2}月\d{1,2}日",
    r"\d{1,2}月\d{1,2}日",
    r"(?:今|明|后)天",
    r"(?:本|下)?周[一二三四五六日天]",
    r"月底|月初|今晚|明早|上午|下午|傍晚|晚上",
]

_MONEY_PATTERN = re.compile(
    r"(?:¥|￥|RMB\s?)?\d{1,3}(?:,\d{3})*(?:\.\d+)?(?:万|千|百)?(?:元|块|人民币|RMB|美元|\$)?"
)
_COMMITMENT_PATTERN = re.compile(
    r"[^。！？\n]{0,24}(?:承诺|截止|尽快|负责|提交|发送|发给|确认|安排|完成|提醒|交付)[^。！？\n]{0,24}"
)
_OWNER_PATTERN = re.compile(
    r"(?:负责人|由|请|交给|联系|发给|提醒)\s*([A-Z][a-z]+(?:\s[A-Z][a-z]+)?|[\u4e00-\u9fff]{2,3})"
)
_PERSON_CUE_PATTERN = re.compile(
    r"(?:^|(?<=[，。；、\s]))([\u4e00-\u9fff]{2,3})(?=(?:承诺|负责|提交|确认|发给|完成|安排|对接|交付))"
)

_TASK_KEYWORDS = {
    "待办",
    "提醒",
    "截止",
    "承诺",
    "负责人",
    "发给",
    "提交",
    "确认",
    "报销",
    "付款",
    "预约",
    "会议",
    "方案",
    "预算",
    "交付",
    "安排",
    "完成",
}

_INTEREST_KEYWORDS = {
    "文章",
    "博客",
    "播客",
    "视频",
    "访谈",
    "研究",
    "观点",
    "分析",
    "趋势",
    "主题",
    "技术",
    "AI",
    "agent",
    "coding",
    "架构",
    "总结",
    "简报",
    "新闻",
}


@dataclass(frozen=True)
class ExtractedEntity:
    """规则抽取出来的轻量实体。"""

    entity_type: str
    value: str
    normalized_value: str
    confidence: float
    evidence: str


@dataclass(frozen=True)
class RuleAnalysis:
    """规则分析的标准输出。"""

    processing_mode: str
    route_reason: str
    route_confidence: float
    item_type: str
    summary: str
    working_text: str
    key_fields: list[str]
    entities: list[ExtractedEntity]


class RuleSignalExtractor:
    """提取实体与主题信号的纯文本工具。"""

    task_keywords = _TASK_KEYWORDS
    interest_keywords = _INTEREST_KEYWORDS

    def build_context(self, title: str, content: str) -> str:
        if title and content:
            return f"{title}\n{content}"
        return title or content

    def normalize_text(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    def count_hits(self, context: str, keywords: Iterable[str]) -> float:
        lowered = context.lower()
        return sum(1.0 for keyword in keywords if keyword.lower() in lowered)

    def contains(self, context: str, keywords: set[str]) -> bool:
        lowered = context.lower()
        return any(keyword.lower() in lowered for keyword in keywords)

    def extract_entities(self, context: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        entities.extend(self._extract_dates(context))
        entities.extend(self._extract_money(context))
        entities.extend(self._extract_commitments(context))
        entities.extend(self._extract_people(context))
        return self._dedupe_entities(entities)

    def extract_topic_hint(self, context: str) -> str:
        counter: Counter[str] = Counter()
        for token in _TOKEN_RE.findall(context.lower()):
            token = token.strip()
            if token in self.task_keywords or token in self.interest_keywords:
                continue
            if len(token) < 2:
                continue
            counter[token] += 1
        top_tokens = [token for token, _ in counter.most_common(3)]
        return self.join_items(top_tokens)

    def describe_entity_signals(self, entities: list[ExtractedEntity]) -> str:
        labels: list[str] = []
        if any(entity.entity_type == "date" for entity in entities):
            labels.append("日期")
        if any(entity.entity_type == "money" for entity in entities):
            labels.append("金额")
        if any(entity.entity_type == "commitment" for entity in entities):
            labels.append("承诺")
        if any(entity.entity_type == "person" for entity in entities):
            labels.append("负责人")
        return self.join_items(labels)

    def pick_entity_values(
        self,
        entities: list[ExtractedEntity],
        entity_types: set[str],
        *,
        limit: int,
    ) -> list[str]:
        picked: list[str] = []
        for entity in entities:
            if entity.entity_type in entity_types:
                picked.append(entity.value)
        return picked[:limit]

    def join_items(self, items: list[str]) -> str:
        return "、".join(item for item in items if item)

    def _extract_dates(self, context: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for pattern in _DATE_PATTERNS:
            for match in re.finditer(pattern, context):
                value = match.group(0).strip()
                entities.append(
                    ExtractedEntity(
                        entity_type="date",
                        value=value,
                        normalized_value=value,
                        confidence=0.84,
                        evidence=value,
                    )
                )
        return entities

    def _extract_money(self, context: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in _MONEY_PATTERN.finditer(context):
            value = match.group(0).strip()
            if not self._looks_like_money(value):
                continue
            entities.append(
                ExtractedEntity(
                    entity_type="money",
                    value=value,
                    normalized_value=value.replace(",", ""),
                    confidence=0.88,
                    evidence=value,
                )
            )
        return entities

    def _extract_commitments(self, context: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in _COMMITMENT_PATTERN.finditer(context):
            value = self.normalize_text(match.group(0))
            entities.append(
                ExtractedEntity(
                    entity_type="commitment",
                    value=value,
                    normalized_value=value,
                    confidence=0.78,
                    evidence=value,
                )
            )
        return entities

    def _extract_people(self, context: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in _OWNER_PATTERN.finditer(context):
            value = match.group(1).strip()
            entities.append(
                ExtractedEntity(
                    entity_type="person",
                    value=value,
                    normalized_value=value,
                    confidence=0.72,
                    evidence=match.group(0).strip(),
                )
            )
        for match in _PERSON_CUE_PATTERN.finditer(context):
            value = match.group(1).strip()
            entities.append(
                ExtractedEntity(
                    entity_type="person",
                    value=value,
                    normalized_value=value,
                    confidence=0.69,
                    evidence=value,
                )
            )
        return entities

    def _dedupe_entities(self, entities: list[ExtractedEntity]) -> list[ExtractedEntity]:
        seen: set[tuple[str, str]] = set()
        unique: list[ExtractedEntity] = []
        for entity in entities:
            key = (entity.entity_type, entity.normalized_value)
            if key in seen:
                continue
            seen.add(key)
            unique.append(entity)
        return unique

    def _looks_like_money(self, value: str) -> bool:
        compact = value.replace(",", "")
        return any(marker in compact for marker in ("元", "块", "万", "人民币", "RMB", "￥", "¥", "$"))
