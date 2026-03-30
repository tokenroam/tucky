import type {
  HomeDashboard,
  InsightBoard,
  InsightCardModel,
  MemoryDetail,
  MemoryItemSummary,
  MemoryProcessingMode,
  MemorySourceType,
  SearchResponse,
  SettingsSnapshot,
  TopicCardModel,
  TopicDetail,
} from "@/shared/model/contracts";
import {
  buildInsightActionLabel,
  buildInsightBoardDescription,
  buildInsightSourceTitles,
  buildInsightTone,
  buildTopicKeyFacts,
  buildTopicPendingItems,
  buildTopicSuggestions,
  buildTopicTimeline,
  sortInsightCards,
} from "./view-helpers";

type EngineMemory = {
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

type EngineTopic = {
  id?: string;
  name: string;
  count: number;
  topic_mode?: string | null;
  summary?: string | null;
  created_at?: string | null;
};

type EngineInsight = {
  id?: string;
  title: string;
  summary?: string | null;
  insight_type?: string | null;
  evidence_memory_ids: number[];
};

/**
 * 这一层负责把引擎响应映射成桌面端视图模型。
 * 页面层不应该知道引擎字段长什么样，只消费这里整理好的结构。
 */
export function mapMemorySummary(memory: EngineMemory): MemoryItemSummary {
  const fallbackFields = [`分类：${memory.item_type}`, `置信度：${Math.round(memory.route_confidence * 100)}%`];
  return {
    id: memory.id,
    title: memory.title,
    sourceType: toSourceType(memory.source_kind),
    processingMode: toMode(memory.processing_mode),
    summary: memory.summary,
    topicName: memory.topic_name,
    updatedAt: memory.created_at,
    keyFields: memory.key_fields && memory.key_fields.length > 0 ? memory.key_fields.slice(0, 4) : fallbackFields,
    nextAction: defaultNextAction(toMode(memory.processing_mode)),
  };
}

export function mapMemoryDetail(memory: EngineMemory, related: EngineMemory[]): MemoryDetail {
  const summary = mapMemorySummary(memory);
  const routeCorrection = memory.user_override?.last_route_correction;
  const evidence = memory.entities && memory.entities.length > 0
    ? memory.entities
        .filter((item) => item.entity_type && item.value)
        .slice(0, 4)
        .map((item) => ({
          label: formatEntityLabel(item.entity_type ?? "signal"),
          detail: item.value ?? "",
        }))
    : [
        { label: "主题", detail: memory.topic_name },
        { label: "类型", detail: memory.item_type },
        { label: "来源", detail: toSourceType(memory.source_kind) },
      ];
  const routeSignals = memory.key_fields && memory.key_fields.length > 0
    ? [memory.route_reason, ...memory.key_fields.slice(0, 3)]
    : [memory.route_reason, `当前按 ${toMode(memory.processing_mode)} 处理`];
  return {
    ...summary,
    routeReason: memory.route_reason,
    routeSignals,
    extractedText: memory.content_text,
    rawPreview: memory.working_text,
    evidence,
    timeline: [
      { label: "创建", time: memory.created_at, description: "内容已经进入本地引擎并完成初步理解。" },
      { label: "路由", time: memory.created_at, description: memory.route_reason },
      ...(routeCorrection
        ? [
            {
              label: "纠正",
              time: routeCorrection.created_at ?? memory.created_at,
              description: `用户改成了 ${toMode(routeCorrection.processing_mode ?? memory.processing_mode)}。`,
            },
          ]
        : []),
    ],
    relatedItems: related.slice(0, 3).map((item) => ({
      id: item.id,
      title: item.title,
      summary: item.summary,
    })),
    actions: [
      { label: "生成待办", tone: "primary", hint: "把当前理解继续推进成行动项" },
      { label: "挂到主题", tone: "secondary", hint: "继续补充同主题材料" },
    ],
  };
}

export function mapTopicCard(topic: EngineTopic): TopicCardModel {
  return {
    id: topic.id ?? `topic-${topic.name}`,
    title: topic.name,
    topicMode: toMode(topic.topic_mode ?? "task"),
    topicType: "project",
    summary: topic.summary ?? `主题“${topic.name}”当前已开始积累相关材料。`,
    itemCount: topic.count,
    updateCount: topic.count,
    updatedAt: topic.created_at ?? "",
    nextAction: "打开主题继续整理上下文。",
  };
}

export function mapTopicDetail(topic: EngineTopic, memories: EngineMemory[]): TopicDetail {
  const card = mapTopicCard(topic);
  const sourceItems = memories
    .map(mapMemorySummary)
    .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt));
  return {
    ...card,
    timeline: buildTopicTimeline(sourceItems),
    keyFacts: buildTopicKeyFacts({
      topicName: topic.name,
      topicMode: card.topicMode,
      updatedAt: card.updatedAt,
      sourceItems,
    }),
    pendingItems: buildTopicPendingItems(sourceItems),
    sourceItems,
    suggestions: buildTopicSuggestions(card.topicMode, sourceItems),
  };
}

export function mapInsightBoard(insights: EngineInsight[]): InsightBoard {
  const items = sortInsightCards(insights.map(mapInsightCard));
  return {
    title: "抽屉儿翻了翻，觉得这些值得你看一眼",
    description: buildInsightBoardDescription(items),
    items,
  };
}

export function mapHomeDashboard(
  memories: EngineMemory[],
  topics: EngineTopic[],
  insights: EngineInsight[],
): HomeDashboard {
  const summaries = memories.map(mapMemorySummary);
  const suggestionItems = sortInsightCards(insights.map(mapInsightCard));
  return {
    hero: {
      title: "先丢进抽屉儿，剩下的我来理",
      subtitle: "当前首页已经接上真实引擎数据，投喂、搜索、主题和建议会优先展示本地结果。",
    },
    quickActions: ["写点什么", "扔张图", "塞个 PDF", "丢段语音", "扔个视频", "拖到这儿"],
    taskFeed: summaries.filter((item) => item.processingMode === "task"),
    interestFeed: summaries.filter((item) => item.processingMode !== "task"),
    suggestions: suggestionItems.slice(0, 3),
    topics: topics.map(mapTopicCard),
    searchHint: "搜一句你还记得的话，或者直接问抽屉儿",
  };
}

export function buildSettingsSnapshot(baseUrl: string): SettingsSnapshot {
  return {
    storageMode: "local-first",
    engineState: `connected: ${baseUrl}`,
    privacyNote: "当前页面已切到真实引擎接口，所有数据默认仍以本地存储和本地处理为先。",
    sourceModes: ["文本", "图片", "PDF", "音频", "视频", "网页摘录"],
  };
}

export function mapSearchResponse(
  query: string,
  memories: EngineMemory[],
  filters: SearchResponse["filters"],
): SearchResponse {
  return {
    query,
    filters,
    results: memories.map((memory) => ({
      ...mapMemorySummary(memory),
      matchReason: `关键词“${query}”命中了标题、摘要、正文或主题。`,
      matchedSignals: buildMatchedSignals(memory),
      snippet: memory.working_text,
      hasDate: hasEntity(memory, "date") || /[0-9]{4}|月|日/.test(memory.content_text),
      hasMoney: hasEntity(memory, "money") || /[0-9]+(元|万)/.test(memory.content_text),
      hasContact: hasEntity(memory, "person") || /@|电话|手机号/.test(memory.content_text),
    })),
    emptyHint: "换个说法试试，或者想想它可能被放进了哪个主题。",
  };
}

function mapInsightCard(insight: EngineInsight): InsightCardModel {
  const type = inferInsightType(insight.insight_type);
  return {
    id: insight.id ?? `insight-${insight.title}`,
    type,
    title: insight.title,
    reason: insight.summary ?? "当前建议由本地规则分析器生成。",
    sourceTitles: buildInsightSourceTitles(insight.evidence_memory_ids),
    actionLabel: buildInsightActionLabel(type, insight.title),
    tone: buildInsightTone(type),
  };
}

function toSourceType(sourceKind: string): MemorySourceType {
  if (sourceKind === "image" || sourceKind === "pdf" || sourceKind === "audio" || sourceKind === "video" || sourceKind === "web_clip") {
    return sourceKind;
  }
  return "text";
}

function toMode(mode: string): MemoryProcessingMode {
  return mode === "interest" || mode === "hybrid" ? mode : "task";
}

function defaultNextAction(mode: MemoryProcessingMode): string {
  return mode === "task" ? "继续推进并生成待办。" : "继续补充材料并考虑生成简报。";
}

function inferInsightType(type?: string | null): InsightCardModel["type"] {
  if (type === "deadline") return "deadline";
  if (type === "commitment") return "commitment";
  if (type === "summary") return "summary";
  if (type === "direction") return "direction";
  return "project";
}

function buildMatchedSignals(memory: EngineMemory) {
  const signals = [...(memory.key_fields ?? []), memory.item_type, memory.topic_name, toMode(memory.processing_mode)];
  const unique = new Set<string>();
  return signals.filter((item) => {
    const normalized = item.trim();
    if (!normalized || unique.has(normalized)) {
      return false;
    }
    unique.add(normalized);
    return true;
  });
}

function hasEntity(memory: EngineMemory, entityType: string) {
  return Boolean(memory.entities?.some((item) => item.entity_type === entityType));
}

function formatEntityLabel(entityType: string) {
  if (entityType === "date") return "日期";
  if (entityType === "money") return "金额";
  if (entityType === "person") return "人物";
  if (entityType === "commitment") return "承诺";
  return "信号";
}
