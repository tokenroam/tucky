import type { EngineClient } from "./types";
import {
  buildSettingsSnapshot,
  mapHomeDashboard,
  mapMemoryDetail,
  mapMemorySummary,
  mapSearchResponse,
  mapTopicDetail,
  mapInsightBoard,
} from "./adapters";
import type { RouteCorrectionResponse } from "@/shared/model/contracts";

type ApiMemory = {
  id: string;
  title: string;
  summary: string;
  content_text: string;
  working_text: string;
  item_type: string;
  processing_mode: string;
  route_reason: string;
  route_confidence: number;
  topic_name: string;
  created_at: string;
  source_kind: string;
  status?: string;
  user_override?: {
    last_route_correction?: {
      processing_mode?: string;
      item_type?: string;
      reason?: string;
      source?: string;
      created_at?: string;
    };
  };
  key_fields?: string[];
  entities?: Array<{
    entity_type?: string;
    value?: string;
  }>;
};

type ApiTopic = {
  id?: string;
  name: string;
  count: number;
  topic_mode?: string | null;
  summary?: string | null;
  created_at?: string | null;
};

type ApiInsight = {
  id?: string;
  title: string;
  summary?: string | null;
  insight_type?: string | null;
  evidence_memory_ids: number[];
};

/**
 * 真实 HTTP typed client。
 * 这层负责和本地引擎联调，并把响应交给 adapters 映射成页面模型。
 */
export function createHttpEngineClient(baseUrl: string): EngineClient {
  const normalizedBaseUrl = baseUrl.replace(/\/$/, "");

  const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
    const response = await fetch(`${normalizedBaseUrl}${path}`, init);
    if (!response.ok) {
      throw new Error(await readEngineError(response));
    }
    return (await response.json()) as T;
  };

  return {
    async ingestText(input) {
      const memory = await request<ApiMemory>("/api/ingest/text", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          title: input.title?.trim() || undefined,
          content: input.content.trim(),
        }),
      });
      return mapMemorySummary(memory);
    },
    async ingestFile(input) {
      // 文件投喂按 multipart 直传，字段名必须和本地引擎约定保持一致。
      const formData = new FormData();
      formData.set("file", input.file);

      const memory = await request<ApiMemory>("/api/ingest/file", {
        method: "POST",
        body: formData,
      });
      return mapMemorySummary(memory);
    },
    async correctMemoryRoute(input) {
      const response = await request<RouteCorrectionResponse>(
        `/api/memories/${input.memoryId}/route-correction`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            processing_mode: input.processingMode,
            correction_reason: input.correctionReason.trim(),
          }),
        },
      );
      return response;
    },
    async getHomeDashboard() {
      const [memories, topics, insights] = await Promise.all([
        request<{ items: ApiMemory[] }>("/api/memories"),
        request<{ items: ApiTopic[] }>("/api/topics"),
        request<{ items: ApiInsight[] }>("/api/insights"),
      ]);
      return mapHomeDashboard(memories.items, topics.items, insights.items);
    },
    async searchMemories(requestPayload) {
      const params = new URLSearchParams();
      params.set("q", requestPayload.query);
      if (requestPayload.filters.mode && requestPayload.filters.mode !== "all") {
        params.set("mode", requestPayload.filters.mode);
      }
      if (requestPayload.filters.sourceType && requestPayload.filters.sourceType !== "all") {
        params.set("source_type", requestPayload.filters.sourceType);
      }
      const response = await request<{ items: Array<{ memory: ApiMemory }> }>(`/api/search?${params.toString()}`);
      return mapSearchResponse(
        requestPayload.query,
        response.items.map((item) => item.memory),
        requestPayload.filters,
      );
    },
    async getMemoryDetail(memoryId) {
      const memory = await request<ApiMemory>(`/api/memories/${memoryId}`);
      const related = await request<{ items: Array<{ memory: ApiMemory }> }>(
        `/api/search?q=${encodeURIComponent(memory.topic_name)}`,
      );
      return mapMemoryDetail(
        memory,
        related.items.map((item) => item.memory).filter((item) => item.id !== memory.id),
      );
    },
    async getTopicDetail(topicId) {
      const topics = await request<{ items: ApiTopic[] }>("/api/topics");
      const topic = topics.items.find((item) => (item.id ?? `topic-${item.name}`) === topicId);
      if (!topic) {
        return null;
      }
      const related = await request<{ items: Array<{ memory: ApiMemory }> }>(
        `/api/search?q=${encodeURIComponent(topic.name)}`,
      );
      return mapTopicDetail(topic, related.items.map((item) => item.memory));
    },
    async getInsightBoard() {
      const insights = await request<{ items: ApiInsight[] }>("/api/insights");
      return mapInsightBoard(insights.items);
    },
    async getSettingsSnapshot() {
      return buildSettingsSnapshot(baseUrl);
    },
  };
}

async function readEngineError(response: Response) {
  try {
    const payload = (await response.clone().json()) as {
      detail?: string;
      message?: string;
      error?: string;
    };
    const detail = payload.detail ?? payload.message ?? payload.error;
    if (detail) {
      return `引擎请求失败：${detail}`;
    }
  } catch {
    // 部分错误响应只会返回纯文本，这里继续往下兜底读取。
  }

  const text = (await response.text()).trim();
  return text
    ? `引擎请求失败：${response.status} ${text}`
    : `引擎请求失败：${response.status} ${response.statusText}`;
}
