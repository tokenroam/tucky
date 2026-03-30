import type {
  HomeDashboard,
  InsightBoard,
  MemoryDetail,
  MemoryItemSummary,
  SearchRequest,
  SearchResponse,
  RouteCorrectionRequest,
  RouteCorrectionResponse,
  SettingsSnapshot,
  TopicDetail,
} from "@/shared/model/contracts";

/**
 * 桌面端消费的 typed client 契约。
 * 这层只规定“前端想拿什么”，不规定引擎怎么实现。
 */
export interface EngineClient {
  ingestText(input: { title?: string; content: string }): Promise<MemoryItemSummary>;
  ingestFile(input: { file: File }): Promise<MemoryItemSummary>;
  correctMemoryRoute(
    input: RouteCorrectionRequest & { memoryId: string },
  ): Promise<RouteCorrectionResponse>;
  getHomeDashboard(): Promise<HomeDashboard>;
  searchMemories(request: SearchRequest): Promise<SearchResponse>;
  getMemoryDetail(memoryId: string): Promise<MemoryDetail | null>;
  getTopicDetail(topicId: string): Promise<TopicDetail | null>;
  getInsightBoard(): Promise<InsightBoard>;
  getSettingsSnapshot(): Promise<SettingsSnapshot>;
}
