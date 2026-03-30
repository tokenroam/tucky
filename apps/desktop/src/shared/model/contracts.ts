/**
 * 桌面端共享契约。
 * 这一层只放稳定视图模型和 typed client 请求/响应类型，方便 feature 和 mock 数据共用。
 */

export type MemorySourceType = "text" | "image" | "pdf" | "audio" | "video" | "web_clip";

export type MemoryProcessingMode = "task" | "interest" | "hybrid";

export interface RouteCorrectionRequest {
  processingMode: MemoryProcessingMode;
  correctionReason: string;
}

export interface RouteCorrectionResponse {
  memoryId: string;
  previousProcessingMode: MemoryProcessingMode;
  correctedProcessingMode: MemoryProcessingMode;
  previousItemType: string;
  correctedItemType: string;
  previousRouteReason: string;
  correctedRouteReason: string;
  correctionReason: string;
  correctedSummary: string;
  correctedWorkingText: string;
  source: string;
  createdAt: string | null;
}

export interface MemoryEvidence {
  label: string;
  detail: string;
}

export interface MemoryTimelineEntry {
  label: string;
  time: string;
  description: string;
}

export interface MemoryAction {
  label: string;
  tone: "primary" | "secondary";
  hint: string;
}

export interface MemoryItemSummary {
  id: string;
  title: string;
  sourceType: MemorySourceType;
  processingMode: MemoryProcessingMode;
  summary: string;
  topicName: string;
  updatedAt: string;
  keyFields: string[];
  nextAction: string;
}

export interface MemorySearchResult extends MemoryItemSummary {
  matchReason: string;
  matchedSignals: string[];
  snippet: string;
  hasDate: boolean;
  hasMoney: boolean;
  hasContact: boolean;
}

export interface MemoryDetail extends MemoryItemSummary {
  routeReason: string;
  routeSignals: string[];
  extractedText: string;
  rawPreview: string;
  evidence: MemoryEvidence[];
  timeline: MemoryTimelineEntry[];
  relatedItems: Array<{
    id: string;
    title: string;
    summary: string;
  }>;
  actions: MemoryAction[];
}

export type TopicMode = MemoryProcessingMode;

export type TopicType = "project" | "area" | "event" | "life_domain";

export interface TopicCardModel {
  id: string;
  title: string;
  topicMode: TopicMode;
  topicType: TopicType;
  summary: string;
  itemCount: number;
  updateCount: number;
  updatedAt: string;
  nextAction: string;
}

export interface TopicTimelineEntry {
  label: string;
  detail: string;
}

export interface TopicDetail extends TopicCardModel {
  timeline: TopicTimelineEntry[];
  keyFacts: string[];
  pendingItems: string[];
  sourceItems: MemoryItemSummary[];
  suggestions: string[];
}

export type InsightType = "project" | "deadline" | "commitment" | "summary" | "direction";

export type InsightTone = "high" | "medium" | "low";

export interface InsightCardModel {
  id: string;
  type: InsightType;
  title: string;
  reason: string;
  sourceTitles: string[];
  actionLabel: string;
  tone: InsightTone;
}

export interface InsightBoard {
  title: string;
  description: string;
  items: InsightCardModel[];
}

export interface SearchFilters {
  mode?: MemoryProcessingMode | "all";
  sourceType?: MemorySourceType | "all";
}

export interface SearchRequest {
  query: string;
  filters: SearchFilters;
}

export interface SearchResponse {
  query: string;
  filters: SearchFilters;
  results: MemorySearchResult[];
  emptyHint: string;
}

export interface HomeDashboard {
  hero: {
    title: string;
    subtitle: string;
  };
  quickActions: string[];
  taskFeed: MemoryItemSummary[];
  interestFeed: MemoryItemSummary[];
  suggestions: InsightCardModel[];
  topics: TopicCardModel[];
  searchHint: string;
}

export interface SettingsSnapshot {
  storageMode: string;
  engineState: string;
  privacyNote: string;
  sourceModes: string[];
}
