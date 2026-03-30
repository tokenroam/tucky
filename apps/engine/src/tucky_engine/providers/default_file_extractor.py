"""提供默认文件抽取运行时。

当前目标不是一次性做完所有解析，而是先把应用服务依赖的“统一抽取协议”站稳：
- 先由组合抽取器负责分发
- 没有更强抽取器时，回退到可解释占位结果
- 后续 image/pdf/audio/video 抽取器只需要实现协议并挂进来
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from tucky_engine.providers.contracts import FileExtractor
from tucky_engine.providers.file_models import ExtractedFile


class CompositeFileExtractor(FileExtractor):
    """按顺序尝试各个抽取器，最后回退到兜底实现。"""

    def __init__(self, extractors: list[FileExtractor], fallback: FileExtractor) -> None:
        self._extractors = extractors
        self._fallback = fallback

    def supports(self, file_name: str, content_type: Optional[str]) -> bool:
        return any(extractor.supports(file_name, content_type) for extractor in self._extractors) or self._fallback.supports(
            file_name,
            content_type,
        )

    def extract(self, file_name: str, content_type: Optional[str], payload: bytes) -> ExtractedFile:
        for extractor in self._extractors:
            if extractor.supports(file_name, content_type):
                return extractor.extract(file_name, content_type, payload)
        return self._fallback.extract(file_name, content_type, payload)


class FallbackFileExtractor(FileExtractor):
    """当没有专用抽取器时，输出可解释的占位文本。

    这里不会假装自己完成了 OCR 或 ASR，只会明确告诉上层：
    文件已接收，但当前还未进入更强的解析器。
    """

    def supports(self, file_name: str, content_type: Optional[str]) -> bool:
        return True

    def extract(self, file_name: str, content_type: Optional[str], payload: bytes) -> ExtractedFile:
        source_type = _infer_source_type(file_name=file_name, content_type=content_type)
        return ExtractedFile(
            source_type=source_type,
            title=file_name,
            content=(
                f"系统已接收文件 {file_name}，类型为 {content_type or 'unknown'}，"
                f"大小约 {len(payload)} 字节。当前先完成入库与占位说明，后续可继续补真实解析。"
            ),
            metadata={
                "extractor": "fallback",
                "placeholder": True,
                "file_name": file_name,
                "content_type": content_type,
                "size_bytes": len(payload),
            },
        )


def _infer_source_type(file_name: str, content_type: Optional[str]) -> str:
    suffix = Path(file_name).suffix.lower()
    if content_type and content_type.startswith("image/") or suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return "image"
    if content_type and content_type.startswith("audio/") or suffix in {".mp3", ".wav", ".m4a"}:
        return "audio"
    if content_type and content_type.startswith("video/") or suffix in {".mp4", ".mov", ".mkv"}:
        return "video"
    if content_type == "application/pdf" or suffix == ".pdf":
        return "pdf"
    return "file"

