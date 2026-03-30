"""管理 SQLite 连接。

当前引擎以 worker 主线版本为准，只保留轻量连接工厂。
初始化 schema 的职责交给具体仓储，避免基础设施层职责重复。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


class SQLiteConnectionFactory:
    """MVP 记忆仓储使用的轻量连接工厂。"""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    @property
    def db_path(self) -> Path:
        return self._db_path

    def ensure_parent_dir(self) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        self.ensure_parent_dir()
        connection = sqlite3.connect(self._db_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection
