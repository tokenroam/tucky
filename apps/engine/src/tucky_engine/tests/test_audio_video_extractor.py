"""音频/视频抽取器测试。"""

from __future__ import annotations

import unittest

from tucky_engine.providers.audio_video_extractor import AudioVideoExtractor


class AudioVideoExtractorTest(unittest.TestCase):
    """验证音频/视频占位抽取器的统一输出结构。"""

    def setUp(self) -> None:
        self.extractor = AudioVideoExtractor()

    def test_supports_audio_and_video_by_extension_or_mime(self) -> None:
        self.assertTrue(self.extractor.supports("voice.mp3", None))
        self.assertTrue(self.extractor.supports("unknown.bin", "audio/wav"))
        self.assertTrue(self.extractor.supports("demo.mp4", None))
        self.assertTrue(self.extractor.supports("unknown.bin", "video/mp4"))
        self.assertFalse(self.extractor.supports("document.txt", None))

    def test_extract_audio_builds_asr_ready_placeholder(self) -> None:
        result = self.extractor.extract(
            "voice_memo_2026.m4a",
            "audio/mp4",
            b"123456",
        )

        self.assertEqual(result.source_type, "audio")
        self.assertEqual(result.title, "voice_memo_2026")
        self.assertIn("ASR", result.content)
        self.assertIn("voice_memo_2026.m4a", result.content)
        self.assertIn("转写", result.content)

        metadata = result.metadata
        self.assertEqual(metadata["media_kind"], "audio")
        self.assertEqual(metadata["source_hint"], "voice_note")
        self.assertTrue(metadata["placeholder"])
        self.assertEqual(metadata["file"]["name"], "voice_memo_2026.m4a")
        self.assertEqual(metadata["file"]["extension"], "m4a")
        self.assertEqual(metadata["file"]["size_bytes"], 6)
        self.assertEqual(metadata["asr"]["status"], "pending")
        self.assertEqual(metadata["visual"]["status"], "not_applicable")
        self.assertIn("ASR 转写", metadata["search_terms"])
        self.assertIn("voice_memo_2026", metadata["search_terms"])

    def test_extract_video_builds_searchable_parsing_plan(self) -> None:
        result = self.extractor.extract(
            "screen_share_demo.mp4",
            "video/mp4",
            b"abcd",
        )

        self.assertEqual(result.source_type, "video")
        self.assertEqual(result.title, "screen_share_demo")
        self.assertIn("关键帧", result.content)
        self.assertIn("OCR", result.content)
        self.assertIn("ASR", result.content)
        self.assertIn("screen_share_demo.mp4", result.content)

        metadata = result.metadata
        self.assertEqual(metadata["media_kind"], "video")
        self.assertEqual(metadata["source_hint"], "screen_recording")
        self.assertTrue(metadata["placeholder"])
        self.assertEqual(metadata["file"]["extension"], "mp4")
        self.assertEqual(metadata["file"]["size_bytes"], 4)
        self.assertEqual(metadata["visual"]["status"], "pending")
        self.assertIn("抽取关键帧", metadata["visual"]["steps"])
        self.assertIn("接入视频解码与抽帧流程", metadata["parsing"]["next_steps"])

    def test_audio_and_video_share_the_same_top_level_schema(self) -> None:
        audio = self.extractor.extract("meeting_note.wav", None, b"a")
        video = self.extractor.extract("meeting_demo.mov", None, b"b")

        self.assertEqual(set(audio.metadata.keys()), set(video.metadata.keys()))
        self.assertEqual(set(audio.metadata["file"].keys()), set(video.metadata["file"].keys()))
        self.assertEqual(set(audio.metadata["parsing"].keys()), set(video.metadata["parsing"].keys()))
        self.assertEqual(set(audio.metadata["asr"].keys()), set(video.metadata["asr"].keys()))
        self.assertEqual(set(audio.metadata["visual"].keys()), set(video.metadata["visual"].keys()))


if __name__ == "__main__":
    unittest.main()
