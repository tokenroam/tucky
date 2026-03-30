"""SQLite 仓储实现。"""

from __future__ import annotations

from datetime import datetime
import sqlite3
from typing import Any, Optional

from tucky_engine.domain.models import Memory, RouteCorrection, Suggestion, TopicStat, TopicSummary
from tucky_engine.infrastructure.database import SQLiteConnectionFactory
from tucky_engine.infrastructure.memory_normalizer import normalize_memory
from tucky_engine.infrastructure.suggestion_planner import build_suggestions
from tucky_engine.infrastructure.sqlite_memory_store import (
    list_route_corrections as store_list_route_corrections,
    list_topic_stats as store_list_topic_stats,
    list_topic_summaries as store_list_topic_summaries,
    record_route_correction as store_record_route_correction,
    row_to_memory,
)
from tucky_engine.infrastructure.sqlite_memory_schema import build_schema_sql


class SQLiteMemoryRepository:
    """基于 SQLite 的 memory 仓储。"""

    def __init__(self, connection_factory: SQLiteConnectionFactory) -> None:
        self._connection_factory = connection_factory

    def init_schema(self) -> None:
        with self._connection_factory.connect() as conn:
            conn.executescript(build_schema_sql())

    def create_memory(self, memory: Memory) -> Memory:
        memory = normalize_memory(memory)
        timestamp = datetime.utcnow().isoformat(timespec="seconds")
        with self._connection_factory.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO memories (
                    source_type, title, content, summary, working_text,
                    item_type, processing_mode, route_reason, route_confidence,
                    status, user_override_json, metadata_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    memory.source_type,
                    memory.title,
                    memory.content,
                    memory.summary,
                    memory.working_text,
                    memory.item_type,
                    memory.processing_mode,
                    memory.route_reason,
                    memory.route_confidence,
                    memory.status,
                    _dump_json(memory.user_override),
                    _dump_json(memory.metadata),
                    timestamp,
                    timestamp,
                ),
            )
            memory_id = int(cursor.lastrowid)
            for topic in dict.fromkeys(memory.topics):
                conn.execute("INSERT INTO memory_topics (memory_id, topic) VALUES (?, ?)", (memory_id, topic))
            conn.commit()
        return self.get_memory(memory_id) or memory

    def list_memories(self, limit: int, offset: int = 0) -> list[Memory]:
        with self._connection_factory.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM memories
                ORDER BY datetime(created_at) DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            return self._attach_topics(conn, rows)

    def get_memory(self, memory_id: int) -> Optional[Memory]:
        with self._connection_factory.connect() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
            if row is None:
                return None
            memories = self._attach_topics(conn, [row])
            return memories[0] if memories else None

    def search_memories(
        self,
        query: str,
        limit: int,
        processing_mode: Optional[str] = None,
        source_type: Optional[str] = None,
    ) -> list[Memory]:
        like_value = f"%{query}%"
        filters: list[str] = [
            """
                (
                    m.title LIKE ?
                    OR m.content LIKE ?
                    OR m.summary LIKE ?
                    OR m.working_text LIKE ?
                    OR mt.topic LIKE ?
                )
            """
        ]
        params: list[Any] = [like_value, like_value, like_value, like_value, like_value]
        if processing_mode:
            filters.append("m.processing_mode = ?")
            params.append(processing_mode)
        if source_type:
            filters.append("m.source_type = ?")
            params.append(source_type)
        with self._connection_factory.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT DISTINCT m.*
                FROM memories AS m
                LEFT JOIN memory_topics AS mt ON mt.memory_id = m.id
                WHERE {' AND '.join(filters)}
                ORDER BY datetime(m.created_at) DESC, m.id DESC
                LIMIT ?
                """,
                (*params, limit),
            ).fetchall()
            return self._attach_topics(conn, rows)

    def list_topic_stats(self, query: Optional[str], limit: int) -> list[TopicStat]:
        with self._connection_factory.connect() as conn:
            return store_list_topic_stats(conn, query, limit)

    def list_topic_summaries(self, query: Optional[str], limit: int) -> list[TopicSummary]:
        with self._connection_factory.connect() as conn:
            return store_list_topic_summaries(conn, query, limit)

    def record_route_correction(self, correction: RouteCorrection) -> RouteCorrection:
        with self._connection_factory.connect() as conn:
            return store_record_route_correction(conn, correction)

    def list_route_corrections(
        self,
        memory_id: Optional[int] = None,
        limit: int = 50,
    ) -> list[RouteCorrection]:
        with self._connection_factory.connect() as conn:
            return store_list_route_corrections(conn, memory_id=memory_id, limit=limit)

    def get_suggestions(self, query: Optional[str] = None, limit: int = 6) -> list[Suggestion]:
        memories = self.list_memories(limit=max(limit * 3, 12), offset=0)
        topic_summaries = self.list_topic_summaries(query=query, limit=max(limit * 2, 8))
        corrections = self.list_route_corrections(limit=max(limit * 3, 12))
        return build_suggestions(memories=memories, topic_summaries=topic_summaries, corrections=corrections, limit=limit)

    def _attach_topics(self, conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[Memory]:
        if not rows:
            return []
        memory_ids = [int(row["id"]) for row in rows]
        placeholders = ",".join("?" for _ in memory_ids)
        topic_rows = conn.execute(
            f"""
            SELECT memory_id, topic
            FROM memory_topics
            WHERE memory_id IN ({placeholders})
            ORDER BY id ASC
            """,
            tuple(memory_ids),
        ).fetchall()
        topics_by_memory: dict[int, list[str]] = {memory_id: [] for memory_id in memory_ids}
        for topic_row in topic_rows:
            topics_by_memory[int(topic_row["memory_id"])].append(topic_row["topic"])
        return [row_to_memory(row, topics_by_memory.get(int(row["id"]), [])) for row in rows]


def _dump_json(value: dict[str, Any]) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
