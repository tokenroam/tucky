"""音频/视频首版抽取器。

这一版不做真实解码，而是把音频/视频文件先统一成可搜索的结构化文本，
并把后续接 ASR、抽帧、OCR、场景切分所需的 metadata 预先铺好。
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from tucky_engine.providers.contracts import FileExtractor
from tucky_engine.providers.file_models import ExtractedFile

_AUDIO_EXTENSIONS = {
    "aac",
    "flac",
    "m4a",
    "mid",
    "midi",
    "mp3",
    "oga",
    "ogg",
    "opus",
    "wav",
    "wma",
}
_VIDEO_EXTENSIONS = {
    "avi",
    "m4v",
    "mkv",
    "mov",
    "mp4",
    "mpeg",
    "mpg",
    "webm",
}

_AUDIO_HINTS = (
    ("meeting_audio", ("meeting", "zoom", "teams", "webinar", "会议", "课堂")),
    ("voice_note", ("voice", "memo", "note", "录音", "语音", "笔记")),
    ("podcast", ("podcast", "播客")),
    ("music_track", ("music", "song", "track", "album", "音乐")),
)
_VIDEO_HINTS = (
    ("screen_recording", ("screen", "screencast", "录屏", "屏幕", "share")),
    ("meeting_recording", ("meeting", "zoom", "teams", "webinar", "会议", "课堂")),
    ("camera_recording", ("camera", "cam", "vlog", "拍摄", "手机")),
    ("live_stream", ("live", "stream", "直播", "livecast")),
    ("movie_clip", ("movie", "film", "trailer", "片段")),
)


class AudioVideoExtractor(FileExtractor):
    """音频/视频占位抽取器。

    目标是先稳定输出结构，再逐步把真正的媒体解析能力接进来。
    """

    def supports(self, file_name: str, content_type: Optional[str]) -> bool:
        return self._detect_media_kind(file_name, content_type) is not None

    def extract(
        self,
        file_name: str,
        content_type: Optional[str],
        payload: bytes,
    ) -> ExtractedFile:
        media_kind = self._detect_media_kind(file_name, content_type)
        if media_kind is None:
            raise ValueError("AudioVideoExtractor 仅支持音频或视频文件")

        normalized_name = self._normalize_file_name(file_name)
        title = Path(normalized_name).stem or normalized_name
        extension = self._file_extension(normalized_name)
        source_hint = self._guess_source_hint(media_kind, normalized_name)
        file_info = self._build_file_info(normalized_name, content_type, payload)
        visual_plan = self._build_visual_plan(media_kind)
        parsing_plan = self._build_parsing_plan(media_kind, source_hint)

        metadata = {
            "placeholder": True,
            "media_kind": media_kind,
            "source_hint": source_hint,
            "file": file_info,
            "parsing": {
                "status": "placeholder",
                "current_step": "结构化占位抽取",
                "next_steps": parsing_plan,
                "upgrade_path": self._build_upgrade_path(media_kind),
            },
            "asr": {
                **self._build_asr_plan(),
                "engine": "future-asr",
                "language": None,
                "transcript": "",
                "segments": [],
                "speaker_labels": [],
                "notes": "预留给后续 ASR 服务，便于直接替换为真实转写结果。",
            },
            "visual": visual_plan,
            "search_terms": self._build_search_terms(
                media_kind, title, extension, source_hint, parsing_plan
            ),
        }

        content = self._build_content(
            media_kind=media_kind,
            file_name=normalized_name,
            content_type=content_type,
            payload_size=len(payload),
            source_hint=source_hint,
            parsing_plan=parsing_plan,
        )
        return ExtractedFile(
            source_type=media_kind,
            title=title,
            content=content,
            metadata=metadata,
        )

    def _detect_media_kind(
        self, file_name: str, content_type: Optional[str]
    ) -> Optional[str]:
        content_type = (content_type or "").strip().lower()
        if content_type.startswith("audio/"):
            return "audio"
        if content_type.startswith("video/"):
            return "video"

        extension = self._file_extension(file_name)
        if extension in _AUDIO_EXTENSIONS:
            return "audio"
        if extension in _VIDEO_EXTENSIONS:
            return "video"
        return None

    def _normalize_file_name(self, file_name: str) -> str:
        normalized = Path(file_name).name.strip()
        return normalized or "unknown-media"

    def _file_extension(self, file_name: str) -> str:
        return Path(file_name).suffix.lower().lstrip(".")

    def _guess_source_hint(self, media_kind: str, file_name: str) -> str:
        haystack = file_name.lower()
        rules = _AUDIO_HINTS if media_kind == "audio" else _VIDEO_HINTS
        for hint, keywords in rules:
            if any(keyword.lower() in haystack for keyword in keywords):
                return hint
        return "unknown"

    def _build_file_info(
        self, file_name: str, content_type: Optional[str], payload: bytes
    ) -> dict[str, object]:
        return {
            "name": file_name,
            "stem": Path(file_name).stem or file_name,
            "extension": self._file_extension(file_name),
            "content_type": (content_type or "application/octet-stream").strip() or "application/octet-stream",
            "size_bytes": len(payload),
        }

    def _build_asr_plan(self) -> dict[str, object]:
        return {
            "status": "pending",
            "steps": [
                "提取音频轨或直接读取音频数据",
                "执行 ASR 转写",
                "补充时间戳和说话人信息",
                "生成可检索摘要与主题标签",
            ],
            "output_fields": ["transcript", "segments", "speaker_labels", "language"],
        }

    def _build_visual_plan(self, media_kind: str) -> dict[str, object]:
        if media_kind == "audio":
            return {
                "status": "not_applicable",
                "steps": [],
                "output_fields": [],
            }
        return {
            "status": "pending",
            "steps": [
                "抽取关键帧",
                "对关键帧执行 OCR",
                "识别场景切换与镜头结构",
                "把画面文字和语音内容合并成可搜索结果",
            ],
            "output_fields": ["keyframes", "ocr_text", "scene_changes", "timeline_summary"],
        }

    def _build_parsing_plan(self, media_kind: str, source_hint: str) -> list[str]:
        base_steps = [
            f"确认媒体类型为 {media_kind}",
            f"来源类型初判为 {source_hint}",
            "收集媒体基础信息并保留给后续解析器",
        ]
        if media_kind == "audio":
            return base_steps + [
                "接入 ASR 服务并产出转写文本",
                "补齐时间戳、语言和说话人分离结果",
            ]
        return base_steps + [
            "接入视频解码与抽帧流程",
            "提取关键帧并执行 OCR/ASR 融合分析",
        ]

    def _build_upgrade_path(self, media_kind: str) -> list[str]:
        if media_kind == "audio":
            return [
                "ASR 转写",
                "时间戳对齐",
                "说话人分离",
                "摘要/主题提取",
            ]
        return [
            "视频解码",
            "关键帧抽取",
            "画面 OCR",
            "ASR 转写",
            "场景切分",
        ]

    def _build_search_terms(
        self,
        media_kind: str,
        title: str,
        extension: str,
        source_hint: str,
        parsing_plan: list[str],
    ) -> list[str]:
        terms = [media_kind, title, extension, source_hint]
        terms.extend(parsing_plan)
        terms.extend(["ASR", "OCR"])
        terms.append("ASR 转写" if media_kind == "audio" else "关键帧 OCR")
        if media_kind == "video":
            terms.append("关键帧")
        else:
            terms.append("转写")
        # 去重但保留顺序，方便全文检索和后续索引。
        seen: set[str] = set()
        unique_terms: list[str] = []
        for term in terms:
            normalized = term.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            unique_terms.append(normalized)
        return unique_terms

    def _build_content(
        self,
        *,
        media_kind: str,
        file_name: str,
        content_type: Optional[str],
        payload_size: int,
        source_hint: str,
        parsing_plan: list[str],
    ) -> str:
        kind_label = "音频" if media_kind == "audio" else "视频"
        source_label = self._format_source_hint(source_hint)
        next_steps = "；".join(parsing_plan[3:]) if len(parsing_plan) > 3 else "待补充"
        lines = [
            f"{kind_label}文件：{file_name}",
            f"来源推断：{source_label}",
            f"文件信息：大小 {payload_size} 字节，MIME {content_type or 'application/octet-stream'}",
            "当前状态：结构化占位抽取，尚未执行真实媒体解码。",
            f"后续解析步骤：{next_steps}",
        ]
        if media_kind == "audio":
            lines.append(
                "未来升级方向：ASR 转写、时间戳、说话人分离、摘要和主题标签。"
            )
        else:
            lines.append(
                "未来升级方向：抽帧、关键帧 OCR、场景切分、语音转写和多模态摘要。"
            )
        return "\n".join(lines)

    def _format_source_hint(self, source_hint: str) -> str:
        labels = {
            "meeting_audio": "会议录音",
            "voice_note": "语音备忘录",
            "podcast": "播客",
            "music_track": "音乐/歌曲",
            "screen_recording": "录屏",
            "meeting_recording": "会议录像",
            "camera_recording": "摄像机/手机拍摄",
            "live_stream": "直播流",
            "movie_clip": "影视片段",
            "unknown": "未知",
        }
        return labels.get(source_hint, source_hint)
