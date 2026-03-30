import type {
  InsightBoard,
  InsightCardModel,
  MemoryItemSummary,
  MemoryProcessingMode,
  TopicTimelineEntry,
} from "@/shared/model/contracts";
import { formatDateTime, formatModeLabel, formatSourceLabel } from "@/shared/lib/format";

/**
 * 这一层只负责把已有视图模型再整理成更适合页面消费的展示语义。
 * 它不触碰网络请求，也不反向影响引擎判断，目的是让 adapters 保持薄而稳。
 */

const INSIGHT_TYPE_PRIORITY: Record<InsightCardModel["type"], number> = {
  deadline: 0,
  commitment: 1,
  direction: 2,
  project: 3,
  summary: 4,
};

const INSIGHT_TONE_PRIORITY: Record<InsightCardModel["tone"], number> = {
  high: 0,
  medium: 1,
  low: 2,
};

export function buildTopicTimeline(sourceItems: MemoryItemSummary[]): TopicTimelineEntry[] {
  return sourceItems
    .slice()
    .sort((left, right) => right.updatedAt.localeCompare(left.updatedAt))
    .slice(0, 6)
    .map((item) => ({
      label: item.title,
      detail: `${formatDateTime(item.updatedAt)} · ${item.summary}`,
    }));
}

export function buildTopicKeyFacts(input: {
  topicName: string;
  topicMode: MemoryProcessingMode;
  updatedAt: string;
  sourceItems: MemoryItemSummary[];
}) {
  const taskCount = input.sourceItems.filter((item) => item.processingMode === "task").length;
  const hybridCount = input.sourceItems.filter((item) => item.processingMode === "hybrid").length;
  const sourcePreview = buildSourcePreview(input.sourceItems);

  return [
    `主题模式：${formatModeLabel(input.topicMode)}`,
    `已收拢 ${input.sourceItems.length} 条记忆，其中 ${taskCount} 条需要推进、${hybridCount} 条需要混合处理。`,
    `主要来源：${sourcePreview}`,
    `最近更新：${formatDateTime(input.updatedAt)}`,
    `当前围绕“${input.topicName}”已经形成可持续回看的上下文。`,
  ];
}

export function buildTopicPendingItems(sourceItems: MemoryItemSummary[]) {
  const ordered = sourceItems
    .slice()
    .sort((left, right) => modeRank(left.processingMode) - modeRank(right.processingMode))
    .slice(0, 4)
    .map((item) => `${pendingVerb(item.processingMode)}「${item.title}」：${item.nextAction}`);

  return ordered;
}

export function buildTopicSuggestions(topicMode: MemoryProcessingMode, sourceItems: MemoryItemSummary[]) {
  const suggestions: string[] = [];
  const modeSet = new Set(sourceItems.map((item) => item.processingMode));

  if (sourceItems.length >= 3) {
    suggestions.push("生成一页主题简报");
  }

  if (topicMode !== "interest" || sourceItems.some((item) => item.processingMode !== "interest")) {
    suggestions.push("梳理下一步行动");
  }

  if (sourceItems.length >= 2) {
    suggestions.push("回看最近变化脉络");
  }

  if (modeSet.size > 1) {
    suggestions.push("检查任务与素材是否需要拆分");
  }

  suggestions.push("继续补充同主题材料");
  return uniqueStrings(suggestions).slice(0, 4);
}

export function buildInsightActionLabel(type: InsightCardModel["type"], title: string) {
  if (type === "deadline" || type === "commitment") {
    return "先看提醒";
  }

  if (type === "summary") {
    return "打开简报";
  }

  if (type === "direction") {
    return "查看方向";
  }

  return title.includes("主题") ? "整理主题" : "继续查看";
}

export function buildInsightTone(type: InsightCardModel["type"]) {
  if (type === "deadline" || type === "commitment") {
    return "high";
  }

  if (type === "direction" || type === "project") {
    return "medium";
  }

  return "low";
}

export function buildInsightBoardDescription(items: InsightCardModel[]): InsightBoard["description"] {
  if (items.length === 0) {
    return "当前还没有足够多的建议信号，继续投喂内容后这里会开始长出提醒和整理建议。";
  }

  const highCount = items.filter((item) => item.tone === "high").length;
  const summaryCount = items.filter((item) => item.type === "summary").length;
  const topicCount = items.filter((item) => item.type === "project" || item.type === "direction").length;
  const parts = [
    highCount > 0 ? `${highCount} 条建议适合优先处理` : null,
    summaryCount > 0 ? `${summaryCount} 条建议更适合整理成简报` : null,
    topicCount > 0 ? `${topicCount} 条建议在提示你回到主题继续推进` : null,
  ].filter(Boolean);

  return parts.length > 0
    ? `${parts.join("，")}。当前建议仍由本地规则分析器生成，后续可替换成更强的决策层。`
    : "当前建议来自本地规则分析器，后续可以替换成更强的决策层。";
}

export function sortInsightCards(items: InsightCardModel[]) {
  return items.slice().sort((left, right) => {
    const typeDelta = INSIGHT_TYPE_PRIORITY[left.type] - INSIGHT_TYPE_PRIORITY[right.type];
    if (typeDelta !== 0) {
      return typeDelta;
    }

    const toneDelta = INSIGHT_TONE_PRIORITY[left.tone] - INSIGHT_TONE_PRIORITY[right.tone];
    if (toneDelta !== 0) {
      return toneDelta;
    }

    const sourceDelta = right.sourceTitles.length - left.sourceTitles.length;
    if (sourceDelta !== 0) {
      return sourceDelta;
    }

    return left.title.localeCompare(right.title, "zh-Hans-CN");
  });
}

export function buildInsightSourceTitles(ids: number[]) {
  return ids.length > 0 ? ids.map((id) => `关联记忆 #${id}`) : ["当前暂无明确来源"];
}

function buildSourcePreview(sourceItems: MemoryItemSummary[]) {
  const labels = uniqueStrings(sourceItems.map((item) => formatSourceLabel(item.sourceType)));
  return labels.length > 0 ? labels.slice(0, 3).join(" / ") : "文本";
}

function modeRank(mode: MemoryProcessingMode) {
  if (mode === "task") return 0;
  if (mode === "hybrid") return 1;
  return 2;
}

function pendingVerb(mode: MemoryProcessingMode) {
  if (mode === "interest") {
    return "补充";
  }

  return "推进";
}

function uniqueStrings(values: string[]) {
  const seen = new Set<string>();
  return values.filter((value) => {
    const normalized = value.trim();
    if (!normalized || seen.has(normalized)) {
      return false;
    }

    seen.add(normalized);
    return true;
  });
}
