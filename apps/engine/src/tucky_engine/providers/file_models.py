"""定义文件抽取阶段的稳定输出结构。

这一层的目标是把“某种文件怎么被解析”的结果统一成一个最小协议，
这样应用服务层不需要知道具体是图片 OCR、PDF 文本抽取，还是音视频占位解析。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ExtractedFile:
    """描述一次文件抽取的统一结果。

    这里保留：
    - `source_type`：后续路由和展示会直接使用
    - `content`：统一搜索和后续智能处理的基础文本
    - `metadata`：给详情页和调试面板补充抽取说明
    """

    source_type: str
    title: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)

