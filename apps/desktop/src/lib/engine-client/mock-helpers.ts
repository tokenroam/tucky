import type {
  MemoryDetail,
  MemoryItemSummary,
  MemoryProcessingMode,
  MemorySourceType,
  RouteCorrectionResponse,
} from "@/shared/model/contracts";

/**
 * mock 客户端的辅助构造函数。
 * 这些逻辑只服务演示数据和详情页回写，不参与真实搜索或后端协议。
 */
export function buildMockSummary(input: {
  id: string;
  title: string;
  summary: string;
  sourceType: MemorySourceType;
  processingMode: MemoryProcessingMode;
  topicName: string;
  keyFields: string[];
}): MemoryItemSummary {
  return {
    id: input.id,
    title: input.title,
    sourceType: input.sourceType,
    processingMode: input.processingMode,
    summary: input.summary,
    topicName: input.topicName,
    updatedAt: new Date().toISOString(),
    keyFields: input.keyFields,
    nextAction: nextActionForMode(input.processingMode),
  };
}

export function buildFallbackTitle(content: string) {
  return content.trim().split("\n")[0]?.slice(0, 24) || "未命名文本";
}

export function summarizeText(content: string) {
  const normalized = content.trim().replace(/\s+/g, " ");
  return normalized.length > 48 ? `${normalized.slice(0, 48)}…` : normalized;
}

export function buildFileSummary(file: File) {
  const sourceLabel = formatSourceType(inferFileSourceType(file));
  return `${sourceLabel}文件 ${file.name} 已进入 mock 投喂链路，后续可以继续查看主题归并和下一步建议。`;
}

export function buildTextKeyFields(content: string) {
  const fields = [`字数：${content.trim().length}`];

  if (/[0-9]{4}|月|日|周|明天|今晚/.test(content)) {
    fields.push("包含时间线索");
  }
  if (/[0-9]+(元|万|块)/.test(content)) {
    fields.push("包含金额信息");
  }
  if (/负责|跟进|提醒|发给|截止|待办/.test(content)) {
    fields.push("包含行动信号");
  }

  return fields.slice(0, 3);
}

export function buildFileKeyFields(file: File) {
  return [
    `类型：${formatSourceType(inferFileSourceType(file))}`,
    `大小：${formatFileSize(file.size)}`,
    file.type ? `MIME：${file.type}` : "MIME：待识别",
  ];
}

export function inferProcessingMode(text: string): MemoryProcessingMode {
  if (/负责|跟进|提醒|发给|截止|报销|待办|方案|会议/.test(text)) {
    return "task";
  }
  if (/文章|访谈|技术|研究|趋势|总结|雷达|话题|PDF/.test(text)) {
    return "interest";
  }
  return "hybrid";
}

export function inferTopicName(text: string) {
  if (/报销/.test(text)) return "报销事项";
  if (/agent|技术|研究|AI/i.test(text)) return "技术主题";
  if (/项目|方案|客户|会议/.test(text)) return "项目推进";
  return "临时收纳";
}

export function inferFileSourceType(file: File): MemorySourceType {
  if (file.type.startsWith("image/")) return "image";
  if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) return "pdf";
  if (file.type.startsWith("audio/")) return "audio";
  if (file.type.startsWith("video/")) return "video";
  return "text";
}

export function nextActionForMode(mode: MemoryProcessingMode) {
  if (mode === "interest") return "继续补充同主题材料，并考虑生成一份简报。";
  if (mode === "hybrid") return "先观察主题归并结果，再决定要不要拆成待办。";
  return "检查抽取结果，并把关键事项继续推进成待办。";
}

export function applyMockRouteCorrection(
  memory: MemoryDetail,
  processingMode: MemoryProcessingMode,
  correctionReason: string,
): RouteCorrectionResponse {
  const previousProcessingMode = memory.processingMode;
  const previousRouteReason = memory.routeReason;
  const previousItemType = inferItemType(memory.title, memory.summary, previousProcessingMode);
  const correctedItemType = inferItemType(memory.title, memory.summary, processingMode);
  const timestamp = new Date().toISOString();
  const reason = correctionReason.trim() || "用户手动纠正路由";

  memory.processingMode = processingMode;
  memory.summary = buildCorrectedSummary(memory.title, processingMode);
  memory.routeReason = buildCorrectedRouteReason(reason, processingMode);
  memory.routeSignals = buildRouteSignals(memory.title, memory.summary, processingMode);
  memory.keyFields = buildCorrectedKeyFields(memory, processingMode);
  memory.nextAction = nextActionForMode(processingMode);
  memory.timeline = [
    ...memory.timeline,
    {
      label: "纠正",
      time: formatTimestamp(timestamp),
      description: `用户将处理模式改为 ${formatMode(processingMode)}。`,
    },
  ];

  return {
    memoryId: memory.id,
    previousProcessingMode,
    correctedProcessingMode: processingMode,
    previousItemType,
    correctedItemType,
    previousRouteReason,
    correctedRouteReason: buildCorrectedRouteReason(reason, processingMode),
    correctionReason: reason,
    correctedSummary: memory.summary,
    correctedWorkingText: `${memory.extractedText}\n${memory.summary}`,
    source: "user",
    createdAt: timestamp,
  };
}

export function formatSourceType(sourceType: MemorySourceType) {
  if (sourceType === "image") return "图片";
  if (sourceType === "pdf") return "PDF";
  if (sourceType === "audio") return "音频";
  if (sourceType === "video") return "视频";
  if (sourceType === "web_clip") return "网页摘录";
  return "文本";
}

function formatFileSize(size: number) {
  if (size >= 1024 * 1024) {
    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  }
  if (size >= 1024) {
    return `${Math.round(size / 1024)} KB`;
  }
  return `${size} B`;
}

export function formatMode(mode: MemoryProcessingMode) {
  return mode === "interest" ? "兴趣型" : mode === "hybrid" ? "混合型" : "事务型";
}

function buildCorrectedSummary(title: string, mode: MemoryProcessingMode) {
  if (mode === "interest") return `${title} 已改为兴趣型处理，后续更适合持续归纳主题。`;
  if (mode === "hybrid") return `${title} 已改为混合型处理，后续会同时保留事实和主题视图。`;
  return `${title} 已改为事务型处理，后续重点围绕具体动作推进。`;
}

function buildCorrectedRouteReason(reason: string, mode: MemoryProcessingMode) {
  return `用户手动改为${formatMode(mode)}：${reason}`;
}

function buildRouteSignals(title: string, summary: string, mode: MemoryProcessingMode) {
  return [formatMode(mode), title, summary].filter(Boolean);
}

function buildCorrectedKeyFields(detail: Pick<MemoryDetail, "keyFields">, mode: MemoryProcessingMode) {
  const fields = [...detail.keyFields];
  fields.unshift(`处理模式：${formatMode(mode)}`);
  return Array.from(new Set(fields)).slice(0, 4);
}

function inferItemType(title: string, summary: string, mode: MemoryProcessingMode) {
  const text = `${title} ${summary}`.toLowerCase();
  if (mode === "task") {
    if (/报销|付款|发票|账单/.test(text)) return "账单/报销";
    if (/预约|复查|会议|行程/.test(text)) return "行程/预约";
    return "待办";
  }
  if (mode === "interest") {
    if (/观点|分析|评论/.test(text)) return "观点/分析";
    return "参考资料";
  }
  return "项目素材";
}

function formatTimestamp(value: string) {
  return `${value.slice(0, 10)} ${value.slice(11, 16)}`;
}
