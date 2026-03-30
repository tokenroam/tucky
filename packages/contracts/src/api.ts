/**
 * API DTO 文件。
 * 职责：冻结 health、ingest、list/get/search 等引擎接口的数据形状。
 * 边界：只描述 HTTP/typed client 需要的数据，不承载任何业务实现。
 * 上游：本地引擎 FastAPI 路由设计与产品交互需求。
 * 下游：前端 typed client、测试 fixture、接口文档。
 */

import type {
  EvidenceAnchor,
  Id,
  InsightStatus,
  InsightType,
  IsoDateTime,
  MemoryItemType,
  MemoryStatus,
  PageInfo,
  PageInput,
  ProcessingMode,
  SearchIntent,
  SortOrder,
  TopicMode,
  TopicStatus,
  TopicType,
  EntityType,
  SourceChannel,
} from "./shared";
import type {
  ActionCandidate,
  Entity,
  ExtractionResult,
  Insight,
  JobRun,
  MemoryItem,
  MemoryTopicLink,
  RawAsset,
  Topic,
} from "./domain";

/** 健康检查中的单项状态。 */
export interface HealthCheckItem {
  name: string;
  status: "ok" | "degraded" | "down";
  detail?: string;
}

/** health 接口返回值。 */
export interface HealthResponse {
  service: string;
  version: string;
  status: "ok" | "degraded" | "down";
  environment: "local" | "dev" | "test" | "prod";
  uptime_seconds: number;
  checked_at: IsoDateTime;
  checks: HealthCheckItem[];
}

/** 文本投喂请求。 */
export interface IngestTextRequest {
  text: string;
  title?: string;
  source_channel: SourceChannel;
  captured_at?: IsoDateTime;
  origin_url?: string;
  language?: string;
  client_request_id?: string;
  metadata?: Record<string, unknown>;
}

/** 文件投喂请求。 */
export interface IngestFileRequest {
  upload_id: string;
  file_name: string;
  mime_type: string;
  size_bytes: number;
  sha256?: string;
  title?: string;
  source_channel: SourceChannel;
  captured_at?: IsoDateTime;
  origin_url?: string;
  client_request_id?: string;
  metadata?: Record<string, unknown>;
}

/** 投喂接口的统一返回值。 */
export interface IngestResponse {
  job_run_id: Id;
  raw_asset_id: Id;
  memory_item_id?: Id;
  status: "pending" | "running" | "succeeded";
  received_at: IsoDateTime;
  message?: string;
}

/** 记忆列表的筛选条件。 */
export interface MemoryFilter {
  query?: string;
  processing_mode?: ProcessingMode;
  status?: MemoryStatus;
  item_type?: MemoryItemType;
  topic_id?: Id;
  entity_type?: EntityType;
  entity_value?: string;
  has_action_candidate?: boolean;
  has_insight?: boolean;
  from?: IsoDateTime;
  to?: IsoDateTime;
}

/** 记忆列表请求。 */
export interface ListMemoriesRequest extends PageInput {
  filters?: MemoryFilter;
  sort_by?: "captured_at" | "created_at" | "updated_at" | "confidence";
  sort_order?: SortOrder;
}

/** 记忆列表中的轻量条目。 */
export interface MemoryListItem {
  id: Id;
  title: string;
  summary: string;
  processing_mode: ProcessingMode;
  item_type: MemoryItemType;
  status: MemoryStatus;
  captured_at: IsoDateTime;
  updated_at: IsoDateTime;
  topic_count: number;
  action_candidate_count: number;
  insight_count: number;
  has_action_candidate: boolean;
}

/** 记忆列表返回值。 */
export interface ListMemoriesResponse {
  page: PageInfo;
  items: MemoryListItem[];
}

/** 记忆详情返回值。 */
export interface MemoryDetailResponse {
  memory_item: MemoryItem;
  raw_asset: RawAsset;
  extraction_results: ExtractionResult[];
  entities: Entity[];
  topics: Topic[];
  memory_topic_links: MemoryTopicLink[];
  action_candidates: ActionCandidate[];
  insights: Insight[];
  job_runs: JobRun[];
}

/** 搜索请求的筛选壳。 */
export interface SearchFilter extends MemoryFilter {
  topic_mode?: TopicMode;
  topic_status?: TopicStatus;
  topic_type?: TopicType;
}

/** 搜索请求。 */
export interface SearchRequest extends PageInput {
  query: string;
  intent?: SearchIntent;
  filters?: SearchFilter;
  include_topics?: boolean;
  include_insights?: boolean;
}

/** 命中的轻量描述。 */
export interface SearchHitBase {
  kind: "memory" | "topic" | "insight";
  id: Id;
  title: string;
  summary: string;
  score: number;
  matched_snippets: string[];
  matched_fields: string[];
  evidence?: EvidenceAnchor[];
}

/** 记忆命中。 */
export interface MemorySearchHit extends SearchHitBase {
  kind: "memory";
  processing_mode: ProcessingMode;
  item_type: MemoryItemType;
  status: MemoryStatus;
  topic_ids: Id[];
  has_action_candidate: boolean;
}

/** 主题命中。 */
export interface TopicSearchHit extends SearchHitBase {
  kind: "topic";
  topic_mode: TopicMode;
  topic_type: TopicType;
  status: TopicStatus;
}

/** 洞察命中。 */
export interface InsightSearchHit extends SearchHitBase {
  kind: "insight";
  topic_id?: Id;
  insight_type: InsightType;
  status: InsightStatus;
  confidence: number;
}

/** 搜索返回值。 */
export interface SearchResponse {
  page: PageInfo;
  intent: SearchIntent;
  query: string;
  hits: Array<MemorySearchHit | TopicSearchHit | InsightSearchHit>;
}

/** 主题列表筛选条件。 */
export interface TopicFilter {
  query?: string;
  topic_mode?: TopicMode;
  topic_type?: TopicType;
  status?: TopicStatus;
}

/** 主题列表请求。 */
export interface ListTopicsRequest extends PageInput {
  filters?: TopicFilter;
  sort_by?: "updated_at" | "created_at" | "name";
  sort_order?: SortOrder;
}

/** 主题列表中的轻量条目。 */
export interface TopicListItem {
  id: Id;
  name: string;
  description?: string;
  topic_mode: TopicMode;
  topic_type: TopicType;
  status: TopicStatus;
  created_at: IsoDateTime;
  updated_at: IsoDateTime;
  memory_count: number;
  action_candidate_count: number;
  insight_count: number;
}

/** 主题列表返回值。 */
export interface ListTopicsResponse {
  page: PageInfo;
  items: TopicListItem[];
}

/** 洞察列表筛选条件。 */
export interface InsightFilter {
  query?: string;
  topic_id?: Id;
  status?: InsightStatus;
  insight_type?: InsightType;
}

/** 洞察列表请求。 */
export interface ListInsightsRequest extends PageInput {
  filters?: InsightFilter;
  sort_by?: "created_at" | "confidence";
  sort_order?: SortOrder;
}

/** 洞察列表中的轻量条目。 */
export interface InsightListItem {
  id: Id;
  topic_id?: Id;
  title: string;
  body: string;
  insight_type: InsightType;
  status: InsightStatus;
  confidence: number;
  created_at: IsoDateTime;
  evidence: EvidenceAnchor[];
}

/** 洞察列表返回值。 */
export interface ListInsightsResponse {
  page: PageInfo;
  items: InsightListItem[];
}
