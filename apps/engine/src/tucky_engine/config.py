"""运行配置。

这里故意不用绑定任何框架外的配置库，减少 MVP 的依赖面。
后续如果需要接入更复杂的配置系统，可以只替换这一层。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


def _engine_root() -> Path:
    # 当前文件位于 src/tucky_engine，下探两级即可回到 apps/engine。
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    """应用运行时配置。"""

    db_path: Path
    default_topic_limit: int = 20
    default_insight_limit: int = 10

    @classmethod
    def from_env(cls) -> "Settings":
        base_dir = _engine_root()
        default_db = base_dir / "data" / "engine.db"
        db_path = Path(os.getenv("TUCKY_ENGINE_DB_PATH", str(default_db))).expanduser()
        topic_limit = int(os.getenv("TUCKY_ENGINE_TOPIC_LIMIT", "20"))
        insight_limit = int(os.getenv("TUCKY_ENGINE_INSIGHT_LIMIT", "10"))
        return cls(
            db_path=db_path,
            default_topic_limit=topic_limit,
            default_insight_limit=insight_limit,
        )
