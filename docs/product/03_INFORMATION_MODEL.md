# 抽屉儿信息模型与检索设计

中文名：抽屉儿
英文名：Tucky

## 1. 设计目标

系统核心不是“文件管理”，而是“记忆单元管理”。每次投喂最终都应该沉淀成一条可检索、可关联、可行动的记忆单元。系统底座统一，但工作表征分为两类：事务型记忆追求全而准，兴趣型记忆追求概括、压缩和主题化消费。

## 2. 核心对象

### 2.1 RawAsset

原始输入对象，保存未经理解的原始材料。

字段建议：

- `id`
- `type`: text / image / pdf / audio / video / web_clip
- `storage_path`
- `mime_type`
- `source_channel`: manual_input / drag_drop / paste / import / trusted_import
- `origin_url`
- `created_at`
- `sha256`
- `size_bytes`

### 2.2 MemoryItem

产品的主对象。每次投喂经过解析后生成一条记忆单元。

字段建议：

- `id`
- `raw_asset_id`
- `title`
- `summary`
- `content_text`
- `working_text`
- `item_type`
- `processing_mode`
- `route_confidence`
- `route_reason`
- `user_override`
- `status`
- `confidence`
- `created_at`
- `updated_at`
- `captured_at`
- `archived_at`

说明：

- `content_text` 是统一检索入口，尽量保留完整抽取文本
- `working_text` 是下游默认消费表征
  - 对 `task`，通常接近完整事实或结构化事实串
  - 对 `interest`，通常是压缩后的主题摘要或观点摘要
- `item_type` 是业务分类，不等同于原始文件类型
- `processing_mode` 建议包括 `task / interest / hybrid`
- `status` 建议包括 `active / archived / ignored / converted_to_action`

### 2.3 ExtractionResult

保存各类解析器和模型输出的结构化结果。

字段建议：

- `id`
- `memory_item_id`
- `extractor_type`: ocr / asr / pdf_parse / video_parse / routing / llm_structuring / rules
- `version`
- `payload_json`
- `created_at`

### 2.4 Entity

从记忆中抽取出的关键实体。

字段建议：

- `id`
- `memory_item_id`
- `entity_type`: date / time / money / person / org / location / contact / url / task_hint
- `value`
- `normalized_value`
- `confidence`
- `span_start`
- `span_end`

### 2.5 Topic

主题或项目，是把碎片组织成可推进上下文的容器。

字段建议：

- `id`
- `name`
- `description`
- `topic_mode`: task / interest / hybrid
- `topic_type`: project / area / event / life_domain
- `status`: active / dormant / completed
- `created_at`
- `updated_at`

### 2.6 MemoryTopicLink

多对多关联表。

字段建议：

- `memory_item_id`
- `topic_id`
- `link_reason`: auto_cluster / user_assign / extracted_entity / route_match / search_action
- `confidence`

### 2.7 ActionCandidate

从记忆中提炼出的潜在动作。

字段建议：

- `id`
- `memory_item_id`
- `topic_id`
- `action_type`: reminder / todo / follow_up / compare / review / digest / watch
- `title`
- `details`
- `due_at`
- `priority`
- `status`
- `evidence_json`

### 2.8 Insight

系统主动分析得出的建议或洞察。

字段建议：

- `id`
- `topic_id`
- `insight_type`: cluster_found / deadline_detected / promise_detected / digest_ready / idea_candidate / summary / pattern
- `title`
- `body`
- `confidence`
- `status`: new / viewed / accepted / dismissed
- `evidence_json`
- `created_at`

## 3. 类型体系

### 3.1 原始输入类型

- 文本
- 图片
- PDF
- 音频
- 视频
- 网页摘录

### 3.2 业务分类体系

初版建议如下：

- 待办
- 账单/报销
- 行程/预约
- 地址/地点
- 联系人信息
- 灵感/想法
- 凭证/证明
- 决策材料
- 项目素材
- 参考资料
- 新闻动态
- 观点/分析

设计原则：

- 业务分类不要太细
- 主题和分类必须分离
- 一条记忆可以多标签，但主分类只保留一个

### 3.3 处理模式

- `task`
  - 默认要求完整事实、结构化字段和证据锚点
  - 适合票据、聊天截图、预约单、报告、要办的事

- `interest`
  - 默认要求压缩后的摘要、观点和主题归并
  - 适合新闻、文章、视频、网页摘录、学习材料

- `hybrid`
  - 同时保留事务视图和兴趣视图
  - 适合与真实项目强相关的参考材料、研究资料、比较素材

## 4. 记忆生命周期

```mermaid
flowchart LR
    A["用户投喂 RawAsset"] --> B["抽取文本"]
    B --> C["路由 task / interest / hybrid"]
    C --> D["生成 MemoryItem"]
    D --> E["分类与实体提取"]
    E --> F["关联 Topic"]
    F --> G["生成 ActionCandidate / Insight"]
    G --> H["用户接受、纠正、忽略、归档"]
```

## 5. 入库流水线

### 5.1 统一流程

1. 保存原始输入
2. 根据类型调用解析器
3. 生成统一文本表示和证据锚点
4. 执行规则抽取
5. 判断 `task / interest / hybrid`
6. 调用文本 LLM 生成摘要、分类、路由解释、结构化字段
7. 写入 MemoryItem、Entity、ExtractionResult
8. 更新检索索引和默认工作表征
9. 尝试关联 Topic
10. 生成 ActionCandidate 和 Insight

### 5.2 各输入类型的差异

文本：

- 直接进入结构化

网页摘录：

- 保留标题、正文、来源、URL
- 优先进入兴趣型或混合型判断

图片：

- 先 OCR
- 识别截图还是拍照文档

PDF：

- 优先文本解析
- 失败时回退 OCR

音频：

- 先 VAD 分段
- 再 ASR 转写
- 最后做摘要和结构化

视频：

- 先抽音轨
- 对音轨做 ASR 转写
- 抽取关键帧并做 OCR
- 按时间轴保留字幕和画面文字锚点
- 再进入路由与结构化

## 6. 检索机制

MVP 建议使用混合检索，但先以结构化过滤 + 全文检索为主，并根据处理模式决定结果的组装方式。

### 6.1 检索层次

1. 精确检索
- 标题、标签、实体值、日期、金额

2. 全文检索
- 统一搜索 `title + summary + content_text + working_text`

3. 语义检索
- 可选增强项，使用本地 embedding 模型

### 6.2 查询解析

对于自然语言查询，先拆出：

- 查询意图：事实找回 / 主题概括 / 下一步建议
- 查询关键词
- 时间范围
- 类型约束
- 处理模式约束
- 主题约束
- 实体约束

示例：

`上周例会里谁说周五前发方案`

可转为：

- 时间：上周
- 主题候选：项目推进 / 会议跟进
- 类型候选：待办 / 决策材料
- 处理模式候选：task
- 查询词：周五前、发方案、谁说

另一个示例：

`最近我存的技术公众号文章都在讲什么`

可转为：

- 查询意图：主题概括
- 主题候选：技术主题 / Agent Engineering
- 处理模式候选：interest
- 查询词：技术公众号文章、最近、讲什么

### 6.3 排序策略

MVP 排序建议：

`综合分 = 全文命中分 + 主题相关分 + 时间接近分 + 实体命中分 + 处理模式匹配分 + 用户最近访问权重`

结果组装建议：

- `task` 查询优先返回证据片段、结构化字段和相关动作
- `interest` 查询优先返回主题概括、来源数量和最近变化
- `hybrid` 查询根据用户问题决定先展示事实视图还是概括视图

## 7. 主题发现与聚类

主题发现不应只依赖 embedding，相对稳妥的做法是：

1. 先基于实体和关键词建立候选簇
2. 再用 LLM 判断这些条目是否属于同一现实任务
3. 同时判断它更像事务主题还是兴趣主题
4. 达到阈值后生成“潜在项目/主题”建议

输入信号包括：

- 高频实体共现
- 时间接近
- 类似动作词
- 同类文件堆积
- 用户已有命名偏好

## 8. 主动建议生成逻辑

### 8.1 规则优先

MVP 建议先做规则驱动，再用 LLM 润色表达。

适合规则检测的内容：

- 日期
- 截止时间
- 承诺语句
- 金额
- 地址
- 联系方式
- 高事务密度信号

### 8.2 LLM 增强

适合 LLM 判断的内容：

- 路由解释
- 主题摘要
- 条目归类解释
- 多条记忆是否构成项目
- 多条兴趣型记忆的主题归纳
- 依据现有材料生成清单、问题列表、主题简报或值得跟进的方向

### 8.3 建议可追溯性

每条建议必须保留 `evidence_json`，至少包括：

- 来源条目 ID
- 触发规则或提示词版本
- 抽取到的关键事实

## 9. Prompt 上下文组装

发送给文本 LLM 的上下文应只包含必要信息：

- 当前条目的抽取文本或压缩后的工作表征
- 已识别实体和证据锚点
- 最近相关主题摘要
- 同主题下近期主动投喂内容的少量摘要
- 少量相似记忆摘要

不要发送：

- 无关原始文件
- 超量历史全文
- 未经筛选的敏感内容
- 原始视频和原始音频
- 未经用户主动投喂或显式导入的外部实时内容

## 10. 删除与归档

### 10.1 删除策略

用户删除一条记忆时，应支持：

- 只删除结构化结果
- 删除原始文件和结构化结果

### 10.2 归档策略

归档不等于删除。归档条目仍可被搜索，但默认不出现在首页活跃区。

### 10.3 主题结束

主题状态允许进入 `completed`，但其下的记忆仍可继续查询、复盘和生成总结。
