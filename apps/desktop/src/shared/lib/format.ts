/**
 * 通用展示格式化函数。
 * 这些都是纯展示逻辑，不参与任何业务判断。
 */
const dateFormatter = new Intl.DateTimeFormat("zh-CN", {
  year: "numeric",
  month: "short",
  day: "numeric",
});

const dateTimeFormatter = new Intl.DateTimeFormat("zh-CN", {
  year: "numeric",
  month: "short",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

export function formatDate(value: string) {
  const date = toSafeDate(value);
  return date ? dateFormatter.format(date) : "时间未记录";
}

export function formatDateTime(value: string) {
  const date = toSafeDate(value);
  return date ? dateTimeFormatter.format(date) : "时间未记录";
}

export function formatCount(value: number, unit = "条") {
  return `${value}${unit}`;
}

export function formatModeLabel(mode: "task" | "interest" | "hybrid") {
  return mode === "task" ? "需要推进" : mode === "interest" ? "值得跟踪" : "混合处理";
}

export function formatTopicTypeLabel(type: "project" | "area" | "event" | "life_domain") {
  if (type === "area") return "长期领域";
  if (type === "event") return "阶段事件";
  if (type === "life_domain") return "生活维度";
  return "主题项目";
}

export function formatInsightTypeLabel(type: "project" | "deadline" | "commitment" | "summary" | "direction") {
  if (type === "deadline") return "截止提醒";
  if (type === "commitment") return "承诺提醒";
  if (type === "summary") return "主题简报";
  if (type === "direction") return "方向线索";
  return "主题建议";
}

export function formatSourceLabel(source: "text" | "image" | "pdf" | "audio" | "video" | "web_clip") {
  const labels = {
    text: "文本",
    image: "图片",
    pdf: "PDF",
    audio: "语音",
    video: "视频",
    web_clip: "网页摘录",
  } as const;

  return labels[source];
}

function toSafeDate(value: string) {
  if (!value.trim()) {
    return null;
  }

  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? null : date;
}
