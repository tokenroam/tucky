"""MVP 冒烟测试。"""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from tucky_engine.config import Settings
from tucky_engine.main import create_app


class EngineSmokeTest(unittest.TestCase):
    """验证最小闭环是否可跑通。"""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self._temp_dir.name) / "test-engine.db"
        settings = Settings(db_path=db_path, default_topic_limit=20, default_insight_limit=10)
        self.client = TestClient(create_app(settings))

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def test_end_to_end_flow(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        text_resp = self.client.post(
            "/v1/ingestions/text",
            json={
                "title": "FastAPI MVP",
                "content": "FastAPI MVP with sqlite memory topic search for local engine",
                "metadata": {"source": "unit-test"},
            },
        )
        self.assertEqual(text_resp.status_code, 200)
        text_memory = text_resp.json()
        self.assertEqual(text_memory["source_type"], "text")
        self.assertTrue(text_memory["topics"])

        file_resp = self.client.post(
            "/v1/ingestions/file",
            json={"file_name": "roadmap.pdf", "note": "product roadmap draft"},
        )
        self.assertEqual(file_resp.status_code, 200)
        file_memory = file_resp.json()
        self.assertEqual(file_memory["source_type"], "file")
        self.assertTrue(file_memory["metadata"]["placeholder"])

        list_resp = self.client.get("/v1/memories")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()), 2)

        detail_resp = self.client.get(f"/v1/memories/{text_memory['id']}")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.json()["title"], "FastAPI MVP")

        search_resp = self.client.get("/v1/search", params={"query": "sqlite"})
        self.assertEqual(search_resp.status_code, 200)
        self.assertEqual(len(search_resp.json()), 1)

        topics_resp = self.client.get("/v1/topics", params={"query": "roadmap"})
        self.assertEqual(topics_resp.status_code, 200)
        self.assertTrue(topics_resp.json())

        insights_resp = self.client.get("/v1/insights", params={"query": "FastAPI"})
        self.assertEqual(insights_resp.status_code, 200)
        self.assertTrue(insights_resp.json())

    def test_api_business_flow_supports_suggestions_and_route_correction(self) -> None:
        materials = [
            "AI coding agent 的产品方向值得继续总结成主题简报。",
            "围绕 agent engineering 的上下文管理和工具调用还可以继续归纳。",
            "这组技术材料已经足够提炼一个值得继续跟进的方向。",
        ]
        for content in materials:
            response = self.client.post("/api/ingest/text", json={"content": content})
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertTrue(payload["summary"])
            self.assertTrue(payload["working_text"])
            self.assertTrue(payload["key_fields"])

        task_resp = self.client.post(
            "/api/ingest/text",
            json={"content": "李明承诺周五前发方案，3月31日前完成报销。"},
        )
        self.assertEqual(task_resp.status_code, 200)
        task_memory = task_resp.json()
        self.assertEqual(task_memory["processing_mode"], "task")

        insights_resp = self.client.get("/api/insights")
        self.assertEqual(insights_resp.status_code, 200)
        insight_titles = [item["title"] for item in insights_resp.json()["items"]]
        self.assertTrue(any("主题" in title or "提醒" in title for title in insight_titles))

        filtered_search = self.client.get(
            "/api/search",
            params={"q": "agent", "mode": "interest", "source_type": "text"},
        )
        self.assertEqual(filtered_search.status_code, 200)
        filtered_items = filtered_search.json()["items"]
        self.assertTrue(filtered_items)
        self.assertTrue(all(item["memory"]["processing_mode"] == "interest" for item in filtered_items))
        self.assertTrue(all(item["memory"]["source_kind"] == "text" for item in filtered_items))

        correction_resp = self.client.post(
            f"/api/memories/{task_memory['id']}/route-correction",
            json={
                "processing_mode": "interest",
                "correction_reason": "这条内容更适合先归档成主题材料。",
            },
        )
        self.assertEqual(correction_resp.status_code, 200)
        correction = correction_resp.json()
        self.assertEqual(correction["corrected_processing_mode"], "interest")

        updated_resp = self.client.get(f"/api/memories/{task_memory['id']}")
        self.assertEqual(updated_resp.status_code, 200)
        updated_memory = updated_resp.json()
        self.assertEqual(updated_memory["processing_mode"], "interest")
        self.assertTrue(updated_memory["user_override"]["last_route_correction"])


if __name__ == "__main__":
    unittest.main()
