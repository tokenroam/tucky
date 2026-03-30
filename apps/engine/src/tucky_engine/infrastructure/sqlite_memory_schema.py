"""SQLite memory 仓储的建表语句。"""

from __future__ import annotations


def build_schema_sql() -> str:
    """返回 memory 仓储需要的建表语句。"""

    return """
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_type TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            summary TEXT NOT NULL DEFAULT '',
            working_text TEXT NOT NULL DEFAULT '',
            item_type TEXT NOT NULL DEFAULT '',
            processing_mode TEXT NOT NULL DEFAULT '',
            route_reason TEXT NOT NULL DEFAULT '',
            route_confidence REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'active',
            user_override_json TEXT NOT NULL DEFAULT '{}',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS memory_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            FOREIGN KEY(memory_id) REFERENCES memories(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS route_corrections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            previous_processing_mode TEXT NOT NULL,
            corrected_processing_mode TEXT NOT NULL,
            previous_item_type TEXT NOT NULL,
            corrected_item_type TEXT NOT NULL,
            previous_route_reason TEXT NOT NULL,
            corrected_route_reason TEXT NOT NULL,
            corrected_summary TEXT NOT NULL DEFAULT '',
            corrected_working_text TEXT NOT NULL DEFAULT '',
            correction_reason TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'user',
            created_at TEXT NOT NULL,
            FOREIGN KEY(memory_id) REFERENCES memories(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_memories_created_at
        ON memories(created_at DESC);

        CREATE INDEX IF NOT EXISTS idx_memory_topics_topic
        ON memory_topics(topic);

        CREATE INDEX IF NOT EXISTS idx_memory_topics_memory_id
        ON memory_topics(memory_id);

        CREATE INDEX IF NOT EXISTS idx_route_corrections_memory_id
        ON route_corrections(memory_id);
    """
