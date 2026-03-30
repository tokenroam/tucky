"""仓储接口定义。

应用层只依赖这里的协议，从而避免直接耦合 SQLite 实现。
"""

from __future__ import annotations

from typing import Optional, Protocol

from tucky_engine.domain.models import Memory, RouteCorrection, Suggestion, TopicStat, TopicSummary


class MemoryRepository(Protocol):
    """Memory 仓储协议。"""

    def init_schema(self) -> None:
        """初始化存储结构。"""

    def create_memory(self, memory: Memory) -> Memory:
        """写入一条 memory 并返回带主键的结果。"""

    def list_memories(self, limit: int, offset: int = 0) -> list[Memory]:
        """按时间倒序列出 memories。"""

    def get_memory(self, memory_id: int) -> Optional[Memory]:
        """按主键获取 memory。"""

    def search_memories(
        self,
        query: str,
        limit: int,
        processing_mode: Optional[str] = None,
        source_type: Optional[str] = None,
    ) -> list[Memory]:
        """执行基础全文模糊搜索。"""

    def list_topic_stats(self, query: Optional[str], limit: int) -> list[TopicStat]:
        """按 memory 数量聚合 topic。"""

    def list_topic_summaries(self, query: Optional[str], limit: int) -> list[TopicSummary]:
        """返回更适合主题和建议生成的聚合视图。"""

    def record_route_correction(self, correction: RouteCorrection) -> RouteCorrection:
        """记录一次路由纠正，并同步更新 memory 的当前状态。"""

    def list_route_corrections(
        self,
        memory_id: Optional[int] = None,
        limit: int = 50,
    ) -> list[RouteCorrection]:
        """列出路由纠正历史。"""

    def get_suggestions(self, query: Optional[str] = None, limit: int = 6) -> list[Suggestion]:
        """生成并返回可直接消费的建议卡片。"""
