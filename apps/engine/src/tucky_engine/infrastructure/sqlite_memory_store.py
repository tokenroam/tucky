"""SQLite 记忆仓储的低层辅助函数。"""

from __future__ import annotations

from datetime import datetime
import json
import sqlite3
from typing import Any, Optional

from tucky_engine.domain.models import Memory, RouteCorrection, TopicStat, TopicSummary


def list_topic_stats(conn: sqlite3.Connection, query: Optional[str], limit: int) -> list[TopicStat]:
    """按 memory 数量聚合 topic。"""

    sql = """
        SELECT mt.topic, COUNT(DISTINCT mt.memory_id) AS memory_count
        FROM memory_topics AS mt
        INNER JOIN memories AS m ON m.id = mt.memory_id
    """
    params: list[Any] = []
    if query:
        like_value = f"%{query}%"
        sql += """
            WHERE mt.topic LIKE ?
               OR m.title LIKE ?
               OR m.content LIKE ?
        """
        params.extend([like_value, like_value, like_value])
    sql += """
        GROUP BY mt.topic
        ORDER BY memory_count DESC, mt.topic ASC
        LIMIT ?
    """
    params.append(limit)
    rows = conn.execute(sql, tuple(params)).fetchall()
    return [TopicStat(name=row["topic"], count=row["memory_count"]) for row in rows]


def list_topic_summaries(conn: sqlite3.Connection, query: Optional[str], limit: int) -> list[TopicSummary]:
    """返回更适合建议生成的 topic 视图。"""

    sql = """
        SELECT
            mt.topic AS topic,
            COUNT(DISTINCT mt.memory_id) AS memory_count,
            MAX(m.id) AS latest_memory_id,
            MAX(m.created_at) AS latest_created_at,
            SUM(CASE WHEN m.processing_mode = 'task' THEN 1 ELSE 0 END) AS task_count,
            SUM(CASE WHEN m.processing_mode = 'interest' THEN 1 ELSE 0 END) AS interest_count,
            SUM(CASE WHEN m.processing_mode = 'hybrid' THEN 1 ELSE 0 END) AS hybrid_count
        FROM memory_topics AS mt
        INNER JOIN memories AS m ON m.id = mt.memory_id
    """
    params: list[Any] = []
    if query:
        like_value = f"%{query}%"
        sql += """
            WHERE mt.topic LIKE ?
               OR m.title LIKE ?
               OR m.content LIKE ?
               OR m.summary LIKE ?
               OR m.working_text LIKE ?
        """
        params.extend([like_value, like_value, like_value, like_value, like_value])
    sql += """
        GROUP BY mt.topic
        ORDER BY memory_count DESC, latest_created_at DESC, mt.topic ASC
        LIMIT ?
    """
    params.append(limit)
    rows = conn.execute(sql, tuple(params)).fetchall()
    return [
        TopicSummary(
            name=row["topic"],
            count=row["memory_count"],
            topic_mode=_dominant_topic_mode(row),
            latest_memory_id=_row_int(row, "latest_memory_id"),
            latest_created_at=_row_datetime(row, "latest_created_at"),
        )
        for row in rows
    ]


def record_route_correction(
    conn: sqlite3.Connection,
    correction: RouteCorrection,
) -> RouteCorrection:
    """记录一次路由纠正，并同步回写 memories 表。"""

    timestamp = datetime.utcnow().isoformat(timespec="seconds")
    current = conn.execute(
        "SELECT * FROM memories WHERE id = ?",
        (correction.memory_id,),
    ).fetchone()
    if current is None:
        raise ValueError(f"memory {correction.memory_id} not found")

    conn.execute(
        """
        INSERT INTO route_corrections (
            memory_id,
            previous_processing_mode,
            corrected_processing_mode,
            previous_item_type,
            corrected_item_type,
            previous_route_reason,
            corrected_route_reason,
            corrected_summary,
            corrected_working_text,
            correction_reason,
            source,
            created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            correction.memory_id,
            correction.previous_processing_mode,
            correction.corrected_processing_mode,
            correction.previous_item_type,
            correction.corrected_item_type,
            correction.previous_route_reason,
            correction.corrected_route_reason,
            correction.corrected_summary,
            correction.corrected_working_text,
            correction.correction_reason,
            correction.source,
            timestamp,
        ),
    )
    correction_id = int(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])
    updated_override = dict(_load_json(current["user_override_json"]))
    updated_override["last_route_correction"] = {
        "processing_mode": correction.corrected_processing_mode,
        "item_type": correction.corrected_item_type,
        "reason": correction.correction_reason,
        "source": correction.source,
        "created_at": timestamp,
    }
    conn.execute(
        """
        UPDATE memories
        SET summary = ?,
            working_text = ?,
            item_type = ?,
            processing_mode = ?,
            route_reason = ?,
            route_confidence = ?,
            status = ?,
            user_override_json = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            correction.corrected_summary or current["summary"],
            correction.corrected_working_text or current["working_text"],
            correction.corrected_item_type,
            correction.corrected_processing_mode,
            correction.corrected_route_reason,
            1.0,
            current["status"],
            json.dumps(updated_override, ensure_ascii=False),
            timestamp,
            correction.memory_id,
        ),
    )
    conn.commit()
    return RouteCorrection(
        id=correction_id,
        created_at=datetime.fromisoformat(timestamp),
        memory_id=correction.memory_id,
        previous_processing_mode=correction.previous_processing_mode,
        corrected_processing_mode=correction.corrected_processing_mode,
        previous_item_type=correction.previous_item_type,
        corrected_item_type=correction.corrected_item_type,
        previous_route_reason=correction.previous_route_reason,
        corrected_route_reason=correction.corrected_route_reason,
        correction_reason=correction.correction_reason,
        corrected_summary=correction.corrected_summary,
        corrected_working_text=correction.corrected_working_text,
        source=correction.source,
    )


def list_route_corrections(
    conn: sqlite3.Connection,
    memory_id: Optional[int] = None,
    limit: int = 50,
) -> list[RouteCorrection]:
    """列出路由纠正历史。"""

    sql = "SELECT * FROM route_corrections"
    params: list[Any] = []
    if memory_id is not None:
        sql += " WHERE memory_id = ?"
        params.append(memory_id)
    sql += " ORDER BY datetime(created_at) DESC, id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, tuple(params)).fetchall()
    return [_row_to_route_correction(row) for row in rows]


def row_to_memory(row: sqlite3.Row, topics: list[str]) -> Memory:
    """把数据库行还原成 Memory。"""

    metadata = _load_json(row["metadata_json"]) if row["metadata_json"] else {}
    return Memory(
        id=int(row["id"]),
        source_type=row["source_type"],
        title=row["title"],
        content=row["content"],
        metadata=metadata,
        topics=topics,
        summary=_row_str(row, "summary", ""),
        working_text=_row_str(row, "working_text", ""),
        item_type=_row_str(row, "item_type", ""),
        processing_mode=_row_str(row, "processing_mode", ""),
        route_reason=_row_str(row, "route_reason", ""),
        route_confidence=float(_row_value(row, "route_confidence", 0.0) or 0.0),
        status=_row_str(row, "status", "active"),
        user_override=_load_json(_row_str(row, "user_override_json", "{}")),
        created_at=_row_datetime(row, "created_at"),
        updated_at=_row_datetime(row, "updated_at"),
    )


def _row_to_route_correction(row: sqlite3.Row) -> RouteCorrection:
    return RouteCorrection(
        id=int(row["id"]),
        memory_id=int(row["memory_id"]),
        previous_processing_mode=row["previous_processing_mode"],
        corrected_processing_mode=row["corrected_processing_mode"],
        previous_item_type=row["previous_item_type"],
        corrected_item_type=row["corrected_item_type"],
        previous_route_reason=row["previous_route_reason"],
        corrected_route_reason=row["corrected_route_reason"],
        correction_reason=row["correction_reason"],
        corrected_summary=row["corrected_summary"],
        corrected_working_text=row["corrected_working_text"],
        source=row["source"],
        created_at=_row_datetime(row, "created_at"),
    )


def _dominant_topic_mode(row: sqlite3.Row) -> str:
    task_count = int(row["task_count"] or 0)
    interest_count = int(row["interest_count"] or 0)
    hybrid_count = int(row["hybrid_count"] or 0)
    if task_count >= interest_count and task_count >= hybrid_count:
        return "task"
    if interest_count >= task_count and interest_count >= hybrid_count:
        return "interest"
    return "hybrid"


def _row_datetime(row: sqlite3.Row, key: str) -> Optional[datetime]:
    value = _row_value(row, key, None)
    return datetime.fromisoformat(value) if value else None


def _row_int(row: sqlite3.Row, key: str) -> Optional[int]:
    value = _row_value(row, key, None)
    return int(value) if value is not None else None


def _row_str(row: sqlite3.Row, key: str, default: str) -> str:
    value = _row_value(row, key, default)
    return str(value) if value is not None else default


def _row_value(row: sqlite3.Row, key: str, default: Any) -> Any:
    if key in row.keys():
        value = row[key]
        if value is not None:
            return value
    return default


def _load_json(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        loaded = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}
