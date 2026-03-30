/**
 * 领域对象文件。
 * 职责：描述抽屉儿 MVP 的核心记忆对象、主题对象、洞察对象和任务对象。
 * 边界：只描述稳定领域语义，不混入 HTTP 细节、UI 状态或存储实现。
 * 上游：产品文档中的信息模型与实施架构。
 * 下游：SQLite schema、API DTO、fixture、前端 entity view model。
 */

import type {
  ActionStatus,
  ActionType,
  Id,
  InsightStatus,
  InsightType,
  IsoDateTime,
  JobRunStatus,
  JobRunType,
  JsonValue,
  MemoryItemType,
  MemoryStatus,
  ProcessingMode,
  RawAssetType,
  SourceChannel,
  TopicMode,
  TopicStatus,
  TopicType,
} from "./shared";

/** 原始资产，保存未理解前的输入材料。 */
export interface RawAsset {
  id: Id;
  type: RawAssetType;
  storage_path: string;
  mime_type: string;
  source_channel: SourceChannel;
  origin_url?: string;
  created_at: IsoDateTime;
  sha256: string;
  size_bytes: number;
  captured_at?: IsoDateTime;
  original_name?: string;
}

/** 抽取结果，记录 OCR / ASR / PDF / 路由 / 结构化等步骤的中间产物。 */
export interface ExtractionResult {
  id: Id;
  memory_item_id: Id;
  extractor_type: "ocr" | "asr" | "pdf_parse" | "video_parse" | "routing" | "llm_structuring" | "rules";
  version: string;
  payload_json: JsonValue;
  created_at: IsoDateTime;
}

/** 结构化实体，给搜索、详情和建议复用。 */
export interface Entity {
  id: Id;
  memory_item_id: Id;
  entity_type: import("./shared").EntityType;
  value: string;
  normalized_value?: string;
  confidence: number;
  span_start?: number;
  span_end?: number;
}

/** 用户对路由或分类的纠正，保证后续提示能参考人工反馈。 */
export interface MemoryUserOverride {
  processing_mode?: ProcessingMode;
  item_type?: MemoryItemType;
  status?: MemoryStatus;
  note?: string;
  updated_at: IsoDateTime;
}

/** 记忆主题关联，多对多关系的最小表达。 */
export interface MemoryTopicLink {
  memory_item_id: Id;
  topic_id: Id;
  link_reason: "auto_cluster" | "user_assign" | "extracted_entity" | "route_match" | "search_action";
  confidence: number;
}

/** 记忆条目，抽屉儿最核心的主对象。 */
export interface MemoryItem {
  id: Id;
  raw_asset_id: Id;
  title: string;
  summary: string;
  content_text: string;
  working_text: string;
  item_type: MemoryItemType;
  processing_mode: ProcessingMode;
  route_confidence: number;
  route_reason: string;
  user_override?: MemoryUserOverride | null;
  status: MemoryStatus;
  confidence: number;
  created_at: IsoDateTime;
  updated_at: IsoDateTime;
  captured_at: IsoDateTime;
  archived_at?: IsoDateTime | null;
}

/** 主题或项目，承接多条记忆的现实上下文。 */
export interface Topic {
  id: Id;
  name: string;
  description?: string;
  topic_mode: TopicMode;
  topic_type: TopicType;
  status: TopicStatus;
  created_at: IsoDateTime;
  updated_at: IsoDateTime;
}

/** 从记忆中提炼出的潜在动作。 */
export interface ActionCandidate {
  id: Id;
  memory_item_id: Id;
  topic_id: Id;
  action_type: ActionType;
  title: string;
  details?: string;
  due_at?: IsoDateTime;
  priority?: number;
  status: ActionStatus;
  evidence_json: JsonValue;
}

/** 系统主动给出的洞察或建议。 */
export interface Insight {
  id: Id;
  topic_id: Id;
  insight_type: InsightType;
  title: string;
  body: string;
  confidence: number;
  status: InsightStatus;
  evidence_json: JsonValue;
  created_at: IsoDateTime;
}

/** 持久化任务队列中的单条运行记录。 */
export interface JobRun {
  id: Id;
  job_type: JobRunType;
  status: JobRunStatus;
  related_raw_asset_id?: Id;
  related_memory_item_id?: Id;
  parent_job_run_id?: Id;
  attempt: number;
  max_attempts: number;
  payload_json?: JsonValue;
  result_json?: JsonValue;
  error_code?: string;
  error_message?: string;
  queued_at: IsoDateTime;
  started_at?: IsoDateTime;
  finished_at?: IsoDateTime;
  created_at: IsoDateTime;
  updated_at: IsoDateTime;
}
