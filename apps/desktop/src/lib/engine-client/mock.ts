import {
  homeDashboard,
  memoryDetails,
  searchIndex,
  settingsSnapshot,
  topicDetails,
} from "@/shared/mock/demo-data";
import type { InsightBoard, SearchRequest, SearchResponse } from "@/shared/model/contracts";
import type { EngineClient } from "./types";
import {
  applyMockRouteCorrection,
  buildFileKeyFields,
  buildFileSummary,
  buildFallbackTitle,
  buildMockSummary,
  buildTextKeyFields,
  inferFileSourceType,
  inferProcessingMode,
  inferTopicName,
  summarizeText,
} from "./mock-helpers";

/**
 * mock typed client。
 * 这里用固定演示数据支撑页面展示，后续替换成真实接口时，页面层不需要改。
 */
function delay<T>(value: T, wait = 120) {
  return new Promise<T>((resolve) => {
    globalThis.setTimeout(() => resolve(value), wait);
  });
}

function matchesQuery(target: string, query: string) {
  return query.trim().length === 0 || target.toLowerCase().includes(query.trim().toLowerCase());
}

function searchMemories(request: SearchRequest): SearchResponse {
  const normalizedQuery = request.query.trim();
  const filtered = searchIndex.filter((item) => {
    const modeOk =
      !request.filters.mode || request.filters.mode === "all" || item.processingMode === request.filters.mode;
    const sourceOk =
      !request.filters.sourceType ||
      request.filters.sourceType === "all" ||
      item.sourceType === request.filters.sourceType;
    const queryOk =
      matchesQuery(item.title, normalizedQuery) ||
      matchesQuery(item.summary, normalizedQuery) ||
      matchesQuery(item.topicName ?? "", normalizedQuery) ||
      matchesQuery(item.snippet, normalizedQuery) ||
      item.matchedSignals.some((signal) => matchesQuery(signal, normalizedQuery));

    return modeOk && sourceOk && queryOk;
  });

  return {
    query: normalizedQuery,
    filters: request.filters,
    results: filtered,
    emptyHint: "换个说法试试，或者想想它可能被放进了哪个主题。",
  };
}

function getInsightBoard(): InsightBoard {
  return {
    title: "抽屉儿翻了翻，觉得这些值得你看一眼",
    description: "这里先用演示卡片承接建议页，后续可以无缝接上真实建议流。",
    items: homeDashboard.suggestions,
  };
}

export function createMockEngineClient(): EngineClient {
  let ingestCount = 0;

  return {
    ingestText: async ({ title, content }) =>
      delay(
        buildMockSummary({
          id: `mock-ingest-text-${++ingestCount}`,
          title: title?.trim() || buildFallbackTitle(content),
          summary: summarizeText(content),
          sourceType: "text",
          processingMode: inferProcessingMode(content),
          topicName: inferTopicName(content),
          keyFields: buildTextKeyFields(content),
        }),
      ),
    ingestFile: async ({ file }) =>
      delay(
        buildMockSummary({
          id: `mock-ingest-file-${++ingestCount}`,
          title: file.name,
          summary: buildFileSummary(file),
          sourceType: inferFileSourceType(file),
          processingMode: inferProcessingMode(file.name),
          topicName: inferTopicName(file.name),
          keyFields: buildFileKeyFields(file),
        }),
      ),
    correctMemoryRoute: async ({ memoryId, processingMode, correctionReason }) => {
      const memory = memoryDetails[memoryId];
      if (!memory) {
        throw new Error(`找不到记忆 ${memoryId}`);
      }
      return delay(applyMockRouteCorrection(memory, processingMode, correctionReason));
    },
    getHomeDashboard: () => delay(homeDashboard),
    searchMemories: (request) => delay(searchMemories(request)),
    getMemoryDetail: (memoryId) => delay(memoryDetails[memoryId] ?? null),
    getTopicDetail: (topicId) => delay(topicDetails[topicId] ?? null),
    getInsightBoard: () => delay(getInsightBoard()),
    getSettingsSnapshot: () => delay(settingsSnapshot),
  };
}
