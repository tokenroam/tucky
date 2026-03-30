/**
 * 共享基础类型文件。
 * 职责：收敛所有契约都会复用的时间、分页、来源、状态、枚举和轻量辅助结构。
 * 边界：不放具体业务实体，只放领域和 API 都必须共享的稳定片段。
 * 上游：产品文档、信息模型、实施架构。
 * 下游：domain.ts、api.ts、typed client、fixture。
 */

/** 全局唯一标识，先用字符串保持跨语言兼容。 */
export type Id = string;

/** ISO8601 时间字符串，契约层统一采用字符串避免时区歧义。 */
export type IsoDateTime = string;

/** JSON 原始值。 */
export type JsonPrimitive = string | number | boolean | null;

/** JSON 对象。 */
export interface JsonObject {
  [key: string]: JsonValue;
}

/** JSON 通用值。 */
export type JsonValue = JsonPrimitive | JsonObject | JsonValue[];

/** 原始输入的来源渠道。 */
export type SourceChannel =
  | "manual_input"
  | "drag_drop"
  | "paste"
  | "import"
  | "trusted_import";

/** 原始资产的媒体类型。 */
export type RawAssetType =
  | "text"
  | "image"
  | "pdf"
  | "audio"
  | "video"
  | "web_clip";

/** 系统默认处理模式。 */
export type ProcessingMode = "task" | "interest" | "hybrid";

/** 记忆条目的生命周期状态。 */
export type MemoryStatus =
  | "active"
  | "archived"
  | "ignored"
  | "converted_to_action";

/** 主题也复用同一套处理模式。 */
export type TopicMode = ProcessingMode;

/** 主题的现实世界类型。 */
export type TopicType = "project" | "area" | "event" | "life_domain";

/** 主题的生命周期状态。 */
export type TopicStatus = "active" | "dormant" | "completed";

/** 业务分类，强调“这是什么”，不等于“系统如何处理”。 */
export type MemoryItemType =
  | "todo"
  | "bill_reimbursement"
  | "itinerary"
  | "location"
  | "contact"
  | "idea"
  | "proof"
  | "decision_material"
  | "project_material"
  | "reference"
  | "news"
  | "analysis";

/** 结构化实体的类型。 */
export type EntityType =
  | "date"
  | "time"
  | "money"
  | "person"
  | "org"
  | "location"
  | "contact"
  | "url"
  | "task_hint";

/** 潜在动作的类型。 */
export type ActionType =
  | "reminder"
  | "todo"
  | "follow_up"
  | "compare"
  | "review"
  | "digest"
  | "watch";

/** 动作候选的生命周期。 */
export type ActionStatus = "new" | "accepted" | "dismissed" | "converted_to_action";

/** 洞察或建议的类型。 */
export type InsightType =
  | "cluster_found"
  | "deadline_detected"
  | "promise_detected"
  | "digest_ready"
  | "idea_candidate"
  | "summary"
  | "pattern";

/** 洞察或建议的生命周期。 */
export type InsightStatus = "new" | "viewed" | "accepted" | "dismissed";

/** 查询意图，直接对应产品文档中的三种自然语言任务。 */
export type SearchIntent = "fact_lookup" | "theme_summary" | "next_step_suggestion";

/** 排序方向。 */
export type SortOrder = "asc" | "desc";

/** 本地任务的类型。 */
export type JobRunType =
  | "ingest_text"
  | "ingest_file"
  | "extract"
  | "route"
  | "structure"
  | "index"
  | "insight"
  | "search"
  | "topic_discovery"
  | "summary";

/** 本地任务的状态。 */
export type JobRunStatus = "pending" | "running" | "succeeded" | "failed" | "cancelled";

/** 通用分页输入。 */
export interface PageInput {
  page?: number;
  page_size?: number;
}

/** 通用分页输出。 */
export interface PageInfo {
  page: number;
  page_size: number;
  total: number;
  has_next: boolean;
}

/** 通用时间范围。 */
export interface TimeRange {
  from?: IsoDateTime;
  to?: IsoDateTime;
}

/** 证据锚点，给详情页、建议和搜索结果做可追溯展示。 */
export interface EvidenceAnchor {
  source_type: "raw_asset" | "memory_item" | "extraction_result";
  source_id: Id;
  snippet: string;
  span_start?: number;
  span_end?: number;
  at?: IsoDateTime;
}

