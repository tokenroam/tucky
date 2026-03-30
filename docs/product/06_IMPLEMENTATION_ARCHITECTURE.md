# 抽屉儿实施级技术方案

中文名：抽屉儿
英文名：Tucky

## 1. 目标与决策原则

这份文档是在现有 PRD、信息模型、原型流程和 MVP 路线图基础上，进一步收敛出的实施级技术方案。目标不是列“可选项”，而是给出一套可以直接开工、同时兼顾高可用、高可维护、可迭代、低耦合和低认知成本的默认方案。

先明确一点：对于抽屉儿这样的本地优先单用户桌面产品，“高可用”不是指云端多活，而是指：

- 离线也能完成核心流程
- 原始资料不丢
- 某个解析器失败不拖垮全链路
- LLM 不可用时，基础入库、检索、规则提醒仍可工作
- 应用重启后任务可以恢复、重试、继续追踪

核心决策原则：

1. 本地优先，远端只做文本增智。
2. 统一入口，系统负责路由到 `task / interest / hybrid`，用户只负责投喂和纠正。
3. 规则优先，LLM 负责补充与润色，不承担基础可靠能力。
4. 先做模块化单体，不做微服务。
5. 只允许少数稳定语言承载业务逻辑，避免多语言混战。
6. 原始资产不可变，结构化结果可重跑、可回溯、可版本化。

## 2. 最终推荐方案

### 2.1 总体架构结论

推荐采用：

- 桌面壳：`Tauri 2`
- 前端：`React 19 + TypeScript + Vite`
- 本地业务引擎：`Python 3.12 + FastAPI`
- 本地数据库：`SQLite + FTS5`
- 原始文件存储：本地文件系统
- OCR / ASR / PDF / Video：Python Worker 适配器
- 远端模型：仅文本 LLM，通过引擎内的 Provider Adapter 调用

不建议把业务主逻辑写在 Rust 里。这里 Rust 只做三件事：

- 桌面应用壳层
- 系统能力桥接，如文件选择、托盘、自动更新、系统密钥存储
- 本地 Python 引擎的生命周期管理

这样做的原因是：

- 前端和产品交互层保持 TypeScript，迭代快。
- OCR、ASR、PDF、Video、Embedding、规则 NLP、LLM 结构化输出等能力，Python 生态最成熟。
- 避免形成 `TypeScript + Rust + Python` 三端都写业务的高认知成本局面。

### 2.2 架构图

```mermaid
flowchart TD
    UI["Tauri Desktop + React UI"] --> API["Local Engine API (FastAPI)"]
    UI --> SHELL["Tauri Shell Layer"]
    SHELL --> KEYCHAIN["OS Keychain / Secure Storage"]
    SHELL --> ENGINE["Engine Process Supervisor"]
    ENGINE --> API

    subgraph CORE["Core Runtime"]
        API --> DB["SQLite + FTS5"]
        API --> FS["Local Asset Storage"]
        API --> OCR["OCR Adapter"]
        API --> ASR["ASR Adapter"]
        API --> PDF["PDF Parser Adapter"]
        API --> VIDEO["Video Adapter"]
        API --> RULES["Rule Engine"]
        API --> ROUTING["Routing Engine"]
        ROUTING --> TASK["Task Representation Pipeline"]
        ROUTING --> INTEREST["Interest Representation Pipeline"]
        ROUTING --> HYBRID["Hybrid Representation Pipeline"]
    end

    subgraph DECISION["Decision Runtime"]
        DECIDER["Decision Provider"]
        LLM["LLM Adapter"]
        DECIDER --> LLM
    end

    subgraph TOOLS["Tool Runtime"]
        REGISTRY["Tool Registry"]
        EXECUTOR["Tool Executor"]
        REGISTRY --> EXECUTOR
    end

    TASK --> DECIDER
    INTEREST --> DECIDER
    HYBRID --> DECIDER
    DECIDER --> REGISTRY
    LLM --> REMOTE["Third-party Text LLM"]
    EXECUTOR --> EXTOOLS["Local / External Tools"]
```

补充边界说明：

- `Core Runtime` 是不可替换的业务核心，负责状态机、规则、路由、索引、存储和任务恢复。
- `Decision Runtime` 是可替换的决策层，MVP 可先用轻量 LLM 编排，后续可替换为成熟 Agent 框架。
- `Tool Runtime` 是统一工具协议层，业务核心和决策层都不直接依赖具体某家模型 SDK 的 tool call 语义。

## 3. 技术选型

### 3.1 桌面端

推荐：

- `Tauri 2`
- `React 19`
- `TypeScript` 开启严格模式
- `Vite`

原因：

- 相比 Electron 更轻，更符合本地优先产品定位。
- 打包桌面壳、管理 sidecar 进程、接系统能力都顺手。
- 前端仍然保留 Web 团队熟悉的研发体验。

约束：

- 不在 Tauri Rust 层堆业务逻辑。
- Tauri Command 保持极少，只做系统桥接，不做领域逻辑。

### 3.2 前端基础组件

推荐：

- 路由：`React Router`
- 服务端状态：`TanStack Query`
- 本地轻状态：`Zustand`
- 表单与校验：`React Hook Form + Zod`
- UI Primitive：`Radix UI`
- 样式：`Tailwind CSS + Design Tokens`

说明：

- 这里不建议引入过重的前端状态框架。
- 也不建议一开始就沉迷于全套“低代码式组件库”；抽屉儿的核心价值在信息反馈和检索组织，不在后台管理式表单。
- 样式层要建立统一 token，例如颜色、间距、圆角、阴影、反馈状态色，避免后期 UI 失控。

### 3.3 本地业务引擎

推荐：

- `Python 3.12`
- `FastAPI`
- `Pydantic v2`
- `SQLAlchemy 2.0`
- `Alembic`

原因：

- OCR / ASR / PDF / LLM 结构化输出相关依赖集中在 Python 生态，避免跨语言反复桥接。
- FastAPI 足够轻，易于本地调试，也方便生成 OpenAPI 契约给前端。
- Pydantic 可以把输入输出、结构化结果和 LLM JSON 输出统一成强类型模型。

边界要求：

- 引擎只监听本机回环地址。
- 前端通过生成的 typed client 调用，不允许散落手写 fetch。
- 引擎内部按模块化单体组织，不拆成本地微服务。

### 3.4 数据库与索引

推荐：

- `SQLite`
- `FTS5`
- `WAL` 模式

原因：

- 本地单用户场景下，SQLite 是最稳妥、认知成本最低的选择。
- FTS5 足够覆盖 MVP 的全文检索和 BM25 排序。
- 不需要额外引入 PostgreSQL、Elasticsearch、Meilisearch 或独立向量库。

明确建议：

- MVP 不引入单独向量数据库。
- 如果后续需要本地语义检索，优先评估 SQLite 同库扩展方案，而不是新增独立服务。

### 3.5 OCR / ASR / PDF / Video

推荐默认实现：

- OCR：`PaddleOCR`
- ASR：`faster-whisper`
- PDF：`PyMuPDF`
- Video：`ffmpeg`

补充策略：

- 图片 OCR 失败时允许人工重试。
- PDF 优先走文本解析，失败或扫描件再回退 OCR。
- 音频必须异步转写，前端展示任务状态，不阻塞主交互。
- 视频统一拆成音轨、关键帧和时间轴锚点三部分处理。
- 视频首版只支持本地文件导入，不做平台抓取器。

不建议：

- 过早为了“全平台轻量”切到更复杂的底层推理方案。
- 同时维护两套主解析链路。

原则是：先用质量更稳的方案打通体验，再做轻量化替换。

### 3.6 实体抽取与规则层

推荐：

- 日期、金额、联系人、URL、地址、承诺语句优先规则抽取
- 使用 Python 原生规则、正则、轻量解析库组合实现
- 主题聚类前置使用关键词、实体共现、时间接近、相似标题等可解释信号
- 路由判断优先看来源类型、动作词、事实密度、实体密度、主题连续性等可解释信号

不建议：

- MVP 阶段引入复杂 NER 大模型或重型知识图谱
- 把日期、金额、提醒类信号完全交给 LLM 猜

抽屉儿的 wow 点建立在“靠谱”之上，所以规则层必须是第一公民。

### 3.7 LLM 层

推荐：

- 使用引擎内部自研的 `LLM Orchestrator`
- 通过 Provider Adapter 对接具体模型供应商
- 所有输出都落到 Pydantic Schema 校验

不建议：

- 一开始引入 LangChain / LlamaIndex 作为核心架构依赖

原因：

- 当前任务模式明确，核心是少量固定能力：摘要、分类、路由解释、结构化补充、主题摘要、清单生成。
- 自研一层薄编排更容易控边界、控成本、控提示词版本。

LLM 层只负责：

- 摘要生成
- 分类建议
- 路由解释与边界样本补充判断
- 多条记忆的主题摘要
- 基于主题生成清单、问题清单、计划、主题简报或值得跟进的方向
- 把规则结果转成自然语言说明

LLM 层不负责：

- OCR
- ASR
- 主召回检索
- 删除归档状态同步
- 基础日期金额识别

## 4. 模块边界

推荐采用“模块化单体 + 清晰分层”，而不是教科书式的重型 DDD，也不是页面和脚本到处横穿。

### 4.1 引擎分层

```text
apps/engine/
  src/tucky_engine/
    api/              # FastAPI 路由、DTO、鉴权与进程健康检查
    application/      # 用例编排、任务流转、事务边界
    domain/           # 核心实体、值对象、规则接口、仓储接口
    infrastructure/   # SQLite、文件存储、OCR/ASR/PDF/Video/LLM 适配器
    workers/          # 异步任务执行器
    prompts/          # 提示词模板与版本
```

职责原则：

- `api` 不写业务规则。
- `application` 只编排，不直接依赖具体三方库。
- `domain` 只放稳定业务概念。
- `infrastructure` 专门承接外部依赖和副作用。
- `workers` 只消费任务，不反向操作 UI。
- 路由和结构化是两个相邻模块，不合并成一个黑盒。

### 4.2 前端分层

```text
apps/desktop/
  src/
    app/              # 应用初始化、路由、Provider
    features/
      ingestion/
      home/
      search/
      memory-detail/
      topics/
      insights/
      settings/
    entities/         # MemoryItem、Topic、Insight 等视图模型
    shared/           # UI 基础组件、hooks、utils、design tokens
    lib/engine-client # 由 OpenAPI 生成或封装的 typed client
```

职责原则：

- 以业务特性拆目录，不以 `components`, `pages`, `utils` 平铺整个项目。
- 跨页面共用的逻辑才能进入 `shared`。
- 页面状态尽量靠 Query Cache 和 URL 参数表达，不要把一切塞进全局 store。

### 4.3 跨端契约层

建议增加单独契约目录：

```text
packages/contracts/
```

内容包括：

- OpenAPI 生成的 TS 类型
- 通用枚举
- 部分稳定 JSON Schema

这样做的收益是：

- UI 和引擎不靠口头约定联调
- 字段改动能尽早暴露
- 后续如果要补移动端或 Web，只要复用契约即可

## 5. 数据流与任务模型

### 5.1 入库流水线

推荐的内部状态机：

`received -> asset_persisted -> extracting -> routing -> structuring -> indexing -> insighting -> ready`

失败态：

`extract_failed / routing_failed / structuring_failed / insight_failed`

关键原则：

1. 先持久化原始资产，再做任何解析。
2. 每一步都必须可重试。
3. 每一步都必须留版本和耗时。
4. 单步失败不影响用户看到已成功部分。
5. 路由结果、路由原因和用户修正都必须持久化。

### 5.2 任务队列

不引入 Redis、Celery、Kafka。

推荐实现：

- 使用 `job_runs` 表作为持久化任务队列
- 引擎启动时拉起本地 asyncio worker pool
- 通过数据库锁和状态字段控制并发

为什么这样更合适：

- 单机本地应用不需要外部消息中间件
- 任务状态天然和业务数据放在一起，排障简单
- 对开发团队认知成本最低

### 5.3 幂等与恢复

必须实现：

- 资产按 `sha256` 去重
- 同一 `raw_asset_id + extractor_type + version` 保持幂等
- 启动恢复时，把长时间停留在 `running` 的任务回退为 `pending`
- 引擎异常退出后可继续处理未完成任务

## 6. 数据存储设计

### 6.1 核心表

沿用现有文档定义，并补充如下约束：

- `raw_assets`
- `memory_items`
- `extraction_results`
- `entities`
- `topics`
- `memory_topic_links`
- `action_candidates`
- `insights`
- `job_runs`
- `settings`
- `prompt_versions`
- `user_feedback`

### 6.2 关键约束

- `raw_assets` 只追加，不覆盖
- `extraction_results` 必须记录 `extractor_type` 和 `version`
- `memory_items` 必须保留 `processing_mode`、`route_reason`、`route_confidence`、`working_text`
- `memory_items` 保留 `status` 和 `captured_at`
- `entities` 尽量保留原文 span，方便详情页解释
- `insights` 和 `action_candidates` 必须保留 `evidence_json`

### 6.3 存储目录建议

```text
data/
  app.db
  assets/
    sha256-prefix/
  derived/
    frames/
    thumbs/
    previews/
  logs/
```

建议按 hash 分层目录，避免单目录文件过多。

## 7. 搜索方案

MVP 采用“按模式过滤 + 结构化过滤 + 全文检索”为主，语义检索后置。

查询处理流程：

1. 前端把自然语言查询提交给引擎
2. Query Parser 拆解关键词、时间、处理模式、类型、主题、实体条件
3. 先执行处理模式和结构化过滤
4. 再执行 FTS5 全文搜索
5. 按综合分排序并返回命中理由

排序建议：

`综合分 = FTS 命中分 + 主题相关分 + 时间接近分 + 实体命中分 + 最近访问权重`

必须返回：

- 命中片段
- 命中原因
- 命中的主题或实体
- 当前条目的处理模式
- 是否有待处理动作

这样搜索结果才符合产品“可找回且可解释”的定位。

## 8. 可维护性与低耦合方案

### 8.1 不要做成“功能穿透式耦合”

以下耦合要避免：

- UI 直接拼接 SQL
- UI 直接知道 OCR/ASR 提示词细节
- Worker 直接改前端展示模型
- LLM Prompt 和业务字段散落在各处

正确做法：

- 前端只依赖 typed client 和稳定 DTO
- Prompt 模板统一集中管理并版本化
- Worker 只写领域结果，不拼装页面文案
- 页面展示模型由前端 feature 层做映射

### 8.2 不要把“处理模式”和“业务分类”混在一起

这和“主题不能等于分类”同样重要。

- `task / interest / hybrid` 是系统如何处理和展示内容
- 业务分类是这条内容在现实世界里更像什么

如果把两者做成一个字段，后面路由纠正、搜索过滤、主题聚类和详情页展示都会互相污染。

### 8.3 不要把“主题”和“分类”混在一起

这是后期最容易失控的地方。

- 分类是稳定、较粗的业务类型
- 主题是动态、可演化的现实任务或上下文

如果一开始把两者做成一个字段，后面检索、建议、聚类都会变乱。

### 8.4 规则、模型、视图分离

必须分成三层：

- 规则输出事实
- Routing Engine 决定默认处理模式
- LLM 输出自然语言表达和补充结构
- 视图层决定如何向用户展示事务视图、兴趣视图或混合视图

这样可以避免后续出现“改一句文案，结果把规则判断也改坏了”的问题。

## 9. 工程治理

### 9.1 仓库组织

推荐使用单仓库：

```text
apps/
  desktop/
  engine/
packages/
  contracts/
  ui/
tests/
  fixtures/
tools/
```

理由：

- 当前产品只有一个桌面端主应用
- 引擎与前端强耦合于同一产品节奏
- 单仓库更适合早期快速迭代、统一版本和统一 fixture

### 9.2 代码质量门槛

前端：

- `TypeScript strict`
- `ESLint`
- `Prettier`
- `Vitest`
- `Playwright`

引擎：

- `Ruff`
- `Pytest`
- `Mypy`
- `Alembic` 迁移校验

共同要求：

- 所有 PR 至少通过 lint、类型检查、单测
- 对 OCR、PDF、ASR、LLM 结果使用 fixture 回归测试
- 对关键信息抽取和建议逻辑做 golden test

### 9.3 文档与架构治理

建议从一开始就建立：

- `docs/adr/` 保存关键架构决策
- `prompt_versions` 表记录上线提示词版本
- `tests/fixtures/` 保存匿名化真实素材

这样做的收益很大：

- 为什么这样选型，后续有人能追溯
- 某次提示词调整带来的回归容易定位
- 产品是否真的在真实素材上变好，可以持续验证

### 9.4 代码硬约束

以下约束按硬规则执行，不作为“建议”处理：

1. 单文件长度约束
- 除非有充分理由，任何代码文件不得超过 `300` 行。
- 若确实超过，必须是“不可自然拆分”的场景，并在文件头中文注释中明确说明为什么不能拆。
- 一旦文件逼近 `250` 行，就应主动拆分模块、类型、适配器、hook、schema 或用例。

2. 中文注释约束
- 代码默认要求高密度中文注释，不能留下“读代码自行体会”的灰区。
- 每个文件开头必须有中文注释，说明这个文件的职责、边界、上游输入、下游输出、主要使用方。
- 每个导出函数、类、核心数据结构、复杂分支、关键字段、状态机转换、容错逻辑都必须有中文注释。
- 注释必须解释“为什么存在、解决什么问题、给谁用、何时调用、失败时会怎样”，不能只复述代码表面语义。
- 禁止出现大段没有上下文解释的业务代码、规则代码、提示词拼接代码、SQL 组装代码。

3. 严格分层依赖约束
- 依赖关系必须单向流动，不能跨层反向依赖。
- 前端只依赖 `contracts`、typed client 和自身视图层，不得直连数据库、解析器或决策实现。
- 引擎内部遵循 `api -> application -> domain` 的调用方向，`infrastructure` 只作为实现注入，不反向污染上层。
- `Decision Runtime` 只能通过抽象协议访问 `Tool Runtime`，不能直接耦合具体模型 SDK。
- 任何跨上下文引用都必须先判断是否应该下沉到 `contracts` 或独立抽象层。

4. 例外处理约束
- 所有违反上述规则的代码都必须标记原因，并在评审时单独说明。
- 例外不能口头约定，必须体现在代码注释或 ADR 中。

## 10. 可观测性与排障

抽屉儿后期最大的维护成本，不会是“写功能”，而是“为什么这条截图没有被正确理解”。

因此 MVP 就要有：

- 每条任务的状态时间线
- 解析耗时
- 每个适配器的版本
- 每次规则命中结果
- 每次路由决策结果、触发信号和用户修正
- 每次 LLM 请求的摘要、token、耗时、失败原因
- 用户纠正记录

建议：

- 引擎使用结构化日志
- 日志默认写本地文件
- UI 增加开发者诊断页或调试面板

不要等到功能多了再补，不然后续优化全靠猜。

## 11. 安全与隐私边界

必须坚持：

- 原始图片、PDF、音频、视频默认不上传
- 远端只发送抽取文本和必要上下文
- 每次发送前可预览
- API Key 存系统安全存储，不放明文配置文件
- 首版任何“结合时事”的输出都只允许引用用户主动投喂内容或显式导入内容

推荐：

- 由 Tauri 壳层对接 OS Keychain
- 引擎只拿运行时凭据，不负责持久化密钥
- 所有 LLM 调用写入审计记录，至少记录模型、时间、数据量和是否脱敏

## 12. 版本化与迭代策略

### 12.1 MVP 阶段

先做：

1. 文本、图片、PDF、音频、视频五类输入
2. 统一入库状态机和路由状态机
3. 反馈卡
4. 详情页
5. 路由结果解释和用户纠正
6. 搜索
7. 主题关联
8. 三类主动建议和主题简报

暂缓：

- 向量检索
- 多端同步
- 复杂知识图谱
- 多模型自动路由
- 深度个性化学习

### 12.2 MVP 后演进

推荐演进顺序：

1. 增加本地 embedding 重排
2. 增加周回顾与主题总结
3. 增加轻量日历/任务工具集成
4. 增加导出、备份、迁移能力

## 13. 明确不推荐的方案

当前阶段不推荐：

1. 微服务
2. 远端数据库
3. Elasticsearch / Milvus / Redis / Kafka 这类独立基础设施
4. LangChain / LlamaIndex 作为主干依赖
5. 把业务逻辑同时铺在 Rust、TypeScript、Python 三层
6. 过早做全自动监听、全设备抓取或通用平台抓取器

这些方案不是永远不能做，而是现在做会明显提高耦合和维护成本，且不直接提升 MVP 成功率。

## 14. 一句话结论

抽屉儿最适合的首版架构不是“云端 AI 系统”，而是“一个由 Tauri 承载、由 Python 本地引擎驱动、以 SQLite 为核心记忆底座、以规则优先和 LLM 补充为原则的本地模块化单体”。

这套方案最符合当前产品目标，也最有利于把首版做得稳、做得快、后面还能继续演进而不推倒重来。
