"""图片 / PDF 抽取器测试。"""

from __future__ import annotations

import unittest

from tucky_engine.providers.image_pdf_extractor import ImagePdfExtractor


class ImagePdfExtractorTest(unittest.TestCase):
    """校验首版抽取器的核心能力与降级策略。"""

    def setUp(self) -> None:
        self.extractor = ImagePdfExtractor()

    def test_supports_pdf_and_images(self) -> None:
        self.assertTrue(self.extractor.supports("report.pdf", "application/pdf"))
        self.assertTrue(self.extractor.supports("slide.png", "image/png"))
        self.assertTrue(self.extractor.supports("diagram.svg", "image/svg+xml"))
        self.assertFalse(self.extractor.supports("notes.txt", "text/plain"))

    def test_extract_pdf_real_text_first(self) -> None:
        payload = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Length 48 >>\nstream\n"
            b"BT\n/F1 12 Tf\n72 712 Td\n(Hello PDF) Tj\nET\n"
            b"endstream\nendobj\n%%EOF\n"
        )

        result = self.extractor.extract("report.pdf", "application/pdf", payload)

        self.assertEqual(result.source_type, "pdf")
        self.assertEqual(result.title, "report")
        self.assertIn("Hello PDF", result.content)
        self.assertEqual(result.metadata["content_kind"], "readable_text")
        self.assertEqual(result.metadata["extraction_mode"], "pdf_content_stream")
        self.assertTrue(result.metadata["text_available"])
        self.assertFalse(result.metadata["placeholder"])

    def test_extract_pdf_falls_back_to_placeholder(self) -> None:
        payload = b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF\n"

        result = self.extractor.extract("scan.pdf", "application/pdf", payload)

        self.assertEqual(result.source_type, "pdf")
        self.assertEqual(result.metadata["content_kind"], "placeholder")
        self.assertEqual(result.metadata["extraction_mode"], "pdf_placeholder")
        self.assertFalse(result.metadata["text_available"])
        self.assertTrue(result.metadata["placeholder"])
        self.assertIn("占位", result.content)

    def test_extract_svg_text_as_readable_image_text(self) -> None:
        payload = (
            '<svg xmlns="http://www.w3.org/2000/svg">'
            "<text x='10' y='20'>标题</text>"
            "<text>第二行</text>"
            "</svg>"
        ).encode("utf-8")

        result = self.extractor.extract("chart.svg", "image/svg+xml", payload)

        self.assertEqual(result.source_type, "image")
        self.assertIn("标题", result.content)
        self.assertIn("第二行", result.content)
        self.assertEqual(result.metadata["content_kind"], "readable_text")
        self.assertEqual(result.metadata["text_origin"], "native_text_image")
        self.assertEqual(result.metadata["extraction_mode"], "svg_text")
        self.assertTrue(result.metadata["text_available"])
        self.assertFalse(result.metadata["placeholder"])

    def test_extract_raster_image_returns_placeholder(self) -> None:
        payload = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x00fakepng"

        result = self.extractor.extract("screenshot.png", "image/png", payload)

        self.assertEqual(result.source_type, "image")
        self.assertEqual(result.metadata["content_kind"], "placeholder")
        self.assertEqual(result.metadata["text_origin"], "placeholder")
        self.assertEqual(result.metadata["extraction_mode"], "image_placeholder")
        self.assertFalse(result.metadata["text_available"])
        self.assertTrue(result.metadata["placeholder"])
        self.assertEqual(result.metadata["reason"], "ocr_not_available")
        self.assertIn("OCR", result.content)


if __name__ == "__main__":
    unittest.main()
