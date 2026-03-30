"""本地规则版分析器。

这是一个无外部依赖的占位实现：
1. topic 提取使用简单分词/停用词规则；
2. insight 生成使用频次和样本拼装。
后续替换成 LLM 或 embedding 流程时，只需要替换本文件。
"""

from __future__ import annotations

from collections import Counter
import re
from typing import Optional

from tucky_engine.domain.models import Insight, Memory, TopicStat
from tucky_engine.providers.contracts import InsightAnalyzer, TopicAnalyzer

_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_-]{2,}")
_STOP_WORDS = {
    "this",
    "that",
    "with",
    "from",
    "have",
    "will",
    "your",
    "about",
    "engine",
    "memory",
    "topic",
    "insight",
    "一个",
    "我们",
    "你们",
    "他们",
    "以及",
    "如果",
    "需要",
    "可以",
    "这个",
    "那个",
    "进行",
    "相关",
    "占位",
    "文件",
}


class LocalKeywordAnalyzer(TopicAnalyzer, InsightAnalyzer):
    """本地关键词分析器。"""

    def extract_topics(self, text: str, limit: int = 5) -> list[str]:
        counter: Counter[str] = Counter()
        for token in _TOKEN_RE.findall(text.lower()):
            token = token.strip()
            if token in _STOP_WORDS:
                continue
            if len(token) < 2:
                continue
            counter[token] += 1
        return [name for name, _ in counter.most_common(limit)]

    def build_insights(
        self,
        query: Optional[str],
        memories: list[Memory],
        topic_stats: list[TopicStat],
        limit: int,
    ) -> list[Insight]:
        insights: list[Insight] = []
        if not memories:
            return [
                Insight(
                    title="暂无匹配 insight",
                    summary="当前查询条件下还没有可分析的 memory。",
                    evidence_memory_ids=[],
                )
            ]

        scoped_memories = memories[: max(limit * 3, 3)]
        if topic_stats:
            top_topic = topic_stats[0]
            evidence = [
                memory.id
                for memory in scoped_memories
                if memory.id is not None and top_topic.name in memory.topics
            ][:3]
            insights.append(
                Insight(
                    title=f"高频主题：{top_topic.name}",
                    summary=(
                        f"在当前结果集中，主题“{top_topic.name}”覆盖 {top_topic.count} 条 memory，"
                        "适合作为后续聚类或摘要入口。"
                    ),
                    evidence_memory_ids=evidence,
                )
            )

        latest = scoped_memories[0]
        if latest.id is not None:
            preview = latest.content.replace("\n", " ").strip()[:80]
            insights.append(
                Insight(
                    title="最新输入动态",
                    summary=f"最近一条 memory 为“{latest.title}”，内容片段：{preview}",
                    evidence_memory_ids=[latest.id],
                )
            )

        if query:
            matched_ids = [
                memory.id for memory in scoped_memories if memory.id is not None
            ][:5]
            insights.append(
                Insight(
                    title=f"查询聚焦：{query}",
                    summary=(
                        f"查询“{query}”命中了 {len(scoped_memories)} 条候选 memory，"
                        "可以在此基础上继续接入更强的排序或总结策略。"
                    ),
                    evidence_memory_ids=matched_ids,
                )
            )

        return insights[:limit]
