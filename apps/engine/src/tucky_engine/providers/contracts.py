"""工具/分析接口。

这里先定义可替换协议，后续接 LLM、向量库、第三方 SDK 时只需要替换实现。
"""

from __future__ import annotations

from typing import Optional, Protocol

from tucky_engine.domain.models import Insight, Memory, TopicStat
from tucky_engine.providers.file_models import ExtractedFile
from tucky_engine.providers.rule_analysis_signals import RuleAnalysis


class TopicAnalyzer(Protocol):
    """负责从文本中提取 topic。"""

    def extract_topics(self, text: str, limit: int = 5) -> list[str]:
        """从输入文本中抽取 topic 列表。"""


class InsightAnalyzer(Protocol):
    """负责从 memories/topic 生成基础 insight。"""

    def build_insights(
        self,
        query: Optional[str],
        memories: list[Memory],
        topic_stats: list[TopicStat],
        limit: int,
    ) -> list[Insight]:
        """生成洞察卡片。"""


class FileExtractor(Protocol):
    """负责把二进制文件抽取成统一文本结构。

    当前协议故意保持很小，方便后续替换成更强的 OCR / PDF / 音视频解析器。
    """

    def supports(self, file_name: str, content_type: Optional[str]) -> bool:
        """判断当前抽取器是否适合处理这份文件。"""

    def extract(
        self,
        file_name: str,
        content_type: Optional[str],
        payload: bytes,
    ) -> ExtractedFile:
        """执行抽取，并返回统一结果。"""


class MemoryAnalyzer(Protocol):
    """把文本、来源和实体信号整理成稳定工作表征的协议。

    应用服务未来只需要面向这个协议工作，不必直接依赖某个具体实现。
    """

    def analyze(
        self,
        *,
        content: str,
        title: Optional[str] = None,
        source_type: str = "text",
    ) -> RuleAnalysis:
        """返回处理模式、路由原因、实体和工作表征。"""
