"""图片 / PDF 首版抽取器。

这一版尽量不引入额外依赖：
- PDF 优先从内容流里提取真实文本
- SVG 这类“文本型图片”直接抽取可读文本
- 传统位图图片在没有 OCR 时退化成占位说明
"""

from __future__ import annotations

import imghdr
import re
import zlib
from pathlib import Path
from typing import Optional
from xml.etree import ElementTree as ET

from tucky_engine.providers.contracts import FileExtractor
from tucky_engine.providers.file_models import ExtractedFile


class ImagePdfExtractor(FileExtractor):
    """面向图片和 PDF 的轻量抽取器。"""

    _PDF_CONTENT_TYPES = {"application/pdf"}
    _SVG_CONTENT_TYPES = {"image/svg+xml", "application/svg+xml"}
    _IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".ico"}

    def supports(self, file_name: str, content_type: Optional[str]) -> bool:
        kind = self._detect_kind(file_name, content_type)
        return kind in {"pdf", "svg", "image"}

    def extract(
        self,
        file_name: str,
        content_type: Optional[str],
        payload: bytes,
    ) -> ExtractedFile:
        kind = self._detect_kind(file_name, content_type)
        title = self._build_title(file_name)

        if kind == "pdf":
            return self._extract_pdf(title, content_type, payload)
        if kind == "svg":
            return self._extract_svg(title, content_type, payload)
        if kind == "image":
            return self._extract_raster_image(title, content_type, payload)
        raise ValueError(f"不支持的文件类型: {file_name}")

    def _extract_pdf(self, title: str, content_type: Optional[str], payload: bytes) -> ExtractedFile:
        chunks = self._extract_pdf_text(payload)
        if chunks:
            content = self._normalize_text(" ".join(chunks))
            return ExtractedFile(
                source_type="pdf",
                title=title,
                content=content,
                metadata={
                    "format": "pdf",
                    "content_kind": "readable_text",
                    "text_origin": "native_text_document",
                    "extraction_mode": "pdf_content_stream",
                    "text_available": True,
                    "placeholder": False,
                    "text_segments": len(chunks),
                    "content_type": content_type or "",
                },
            )

        return ExtractedFile(
            source_type="pdf",
            title=title,
            content=f"{title} 是一份 PDF 文件，但当前首版抽取器没有拿到可读文本，已先保留占位内容。",
            metadata={
                "format": "pdf",
                "content_kind": "placeholder",
                "text_origin": "placeholder",
                "extraction_mode": "pdf_placeholder",
                "text_available": False,
                "placeholder": True,
                "reason": "pdf_text_not_found",
                "content_type": content_type or "",
            },
        )

    def _extract_svg(self, title: str, content_type: Optional[str], payload: bytes) -> ExtractedFile:
        texts = self._extract_svg_text(payload)
        if texts:
            content = self._normalize_text("\n".join(texts))
            return ExtractedFile(
                source_type="image",
                title=title,
                content=content,
                metadata={
                    "format": "svg",
                    "content_kind": "readable_text",
                    "text_origin": "native_text_image",
                    "extraction_mode": "svg_text",
                    "text_available": True,
                    "placeholder": False,
                    "text_segments": len(texts),
                    "content_type": content_type or "",
                },
            )

        return self._placeholder_image(title, content_type, "svg_empty_text", "SVG 图片未找到可读文本，已回退为占位说明。", detected_format="svg")

    def _extract_raster_image(self, title: str, content_type: Optional[str], payload: bytes) -> ExtractedFile:
        detected_format = self._detect_image_format(title, content_type, payload)
        return self._placeholder_image(
            title,
            content_type,
            "ocr_not_available",
            f"{title} 是一张 {detected_format or '图片'}，当前未启用 OCR，因此先保留占位说明。",
            detected_format=detected_format,
        )

    def _placeholder_image(
        self,
        title: str,
        content_type: Optional[str],
        reason: str,
        content: str,
        *,
        detected_format: str,
    ) -> ExtractedFile:
        return ExtractedFile(
            source_type="image",
            title=title,
            content=content,
            metadata={
                "format": detected_format,
                "content_kind": "placeholder",
                "text_origin": "placeholder",
                "extraction_mode": "image_placeholder",
                "text_available": False,
                "placeholder": True,
                "reason": reason,
                "ocr_available": False,
                "content_type": content_type or "",
            },
        )

    def _extract_svg_text(self, payload: bytes) -> list[str]:
        try:
            root = ET.fromstring(payload.decode("utf-8", errors="ignore"))
        except ET.ParseError:
            return []

        texts: list[str] = []
        for element in root.findall(".//{*}text"):
            text = self._normalize_text("".join(element.itertext()))
            if text:
                texts.append(text)
        return texts

    def _extract_pdf_text(self, payload: bytes) -> list[str]:
        candidates = [payload, *self._iter_pdf_stream_candidates(payload)]
        texts: list[str] = []
        seen: set[str] = set()
        for candidate in candidates:
            content = candidate.decode("latin1", errors="ignore")
            for chunk in self._extract_pdf_text_from_content(content):
                normalized = self._normalize_text(chunk)
                if normalized and normalized not in seen:
                    seen.add(normalized)
                    texts.append(normalized)
        return texts

    def _iter_pdf_stream_candidates(self, payload: bytes) -> list[bytes]:
        candidates: list[bytes] = []
        for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", payload, re.DOTALL):
            body = match.group(1)
            candidates.append(body)
            try:
                candidates.append(zlib.decompress(body))
            except zlib.error:
                pass
        return candidates

    def _extract_pdf_text_from_content(self, content: str) -> list[str]:
        chunks: list[str] = []
        for match in re.finditer(r"\(((?:\\.|[^\\()])*)\)\s*(?:Tj|['\"])", content, re.DOTALL):
            chunks.append(self._decode_pdf_literal_string(match.group(1)))

        for array_match in re.finditer(r"\[(.*?)\]\s*TJ", content, re.DOTALL):
            array_text = array_match.group(1)
            for item in re.finditer(r"\(((?:\\.|[^\\()])*)\)|<([0-9A-Fa-f\s]+)>", array_text, re.DOTALL):
                literal = item.group(1)
                hex_text = item.group(2)
                if literal is not None:
                    chunks.append(self._decode_pdf_literal_string(literal))
                elif hex_text is not None:
                    chunks.append(self._decode_pdf_hex_string(hex_text))
        return [chunk for chunk in chunks if chunk.strip()]

    def _decode_pdf_literal_string(self, raw: str) -> str:
        pieces: list[str] = []
        index = 0
        while index < len(raw):
            char = raw[index]
            if char != "\\":
                pieces.append(char)
                index += 1
                continue

            index += 1
            if index >= len(raw):
                break

            escape = raw[index]
            if escape in {"n", "r", "t", "b", "f", "(", ")", "\\"}:
                mapping = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}
                pieces.append(mapping.get(escape, escape))
            elif escape in {"\n", "\r"}:
                if escape == "\r" and index + 1 < len(raw) and raw[index + 1] == "\n":
                    index += 1
            elif escape.isdigit():
                octal = escape
                for _ in range(2):
                    if index + 1 < len(raw) and raw[index + 1] in "01234567":
                        index += 1
                        octal += raw[index]
                    else:
                        break
                pieces.append(chr(int(octal, 8)))
            else:
                pieces.append(escape)
            index += 1

        return self._decode_pdf_text_bytes("".join(pieces).encode("latin1", errors="ignore"))

    def _decode_pdf_hex_string(self, raw: str) -> str:
        hex_text = re.sub(r"\s+", "", raw)
        if len(hex_text) % 2 == 1:
            hex_text += "0"
        try:
            data = bytes.fromhex(hex_text)
        except ValueError:
            return ""
        return self._decode_pdf_text_bytes(data)

    def _decode_pdf_text_bytes(self, data: bytes) -> str:
        if not data:
            return ""
        if data.startswith(b"\xfe\xff"):
            return data[2:].decode("utf-16-be", errors="ignore")
        if data.startswith(b"\xff\xfe"):
            return data[2:].decode("utf-16-le", errors="ignore")
        for encoding in ("utf-8", "utf-16-be", "utf-16-le", "latin1"):
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        return data.decode("latin1", errors="ignore")

    def _detect_kind(self, file_name: str, content_type: Optional[str]) -> str:
        normalized_type = (content_type or "").lower()
        suffix = Path(file_name).suffix.lower()
        if normalized_type in self._PDF_CONTENT_TYPES or suffix == ".pdf":
            return "pdf"
        if normalized_type in self._SVG_CONTENT_TYPES or suffix == ".svg":
            return "svg"
        if normalized_type.startswith("image/") or suffix in self._IMAGE_SUFFIXES:
            return "image"
        return "unknown"

    def _detect_image_format(self, file_name: str, content_type: Optional[str], payload: bytes) -> str:
        normalized_type = (content_type or "").lower()
        if normalized_type.startswith("image/"):
            return normalized_type.split("/", 1)[1]
        detected = imghdr.what(None, h=payload)
        if detected:
            return detected
        suffix = Path(file_name).suffix.lower().lstrip(".")
        return suffix or "image"

    def _build_title(self, file_name: str) -> str:
        stem = Path(file_name).stem.strip()
        return stem or Path(file_name).name or "untitled"

    def _normalize_text(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()
