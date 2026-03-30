# 抽屉儿技术架构

中文名：抽屉儿
英文名：Tucky

## 1. 架构目标

在不牺牲隐私和成本控制的前提下，实现“本地感知 + 文本 LLM 增智”，并支持统一入口下的事务型、兴趣型、混合型记忆分流。

原则：

1. OCR、ASR、视频解析、文档解析、索引尽量本地完成。
2. 路由决策由规则、实体信号和 LLM 辅助共同完成，不完全依赖 LLM。
3. 事务型记忆默认保留完整事实表征，兴趣型记忆默认保留压缩表征。
4. 第三方能力最多使用文本 LLM。
5. 原始图片、PDF、音频、视频默认不上传。
6. 即使 LLM 不可用，系统也要保留基础可用性。

## 2. 总体架构

```mermaid
flowchart TD
    A["桌面端 UI"] --> B["本地应用服务层"]
    A --> S["系统壳层 / Keychain / Sidecar Manager"]

    subgraph CORE["业务核心层"]
        B --> C["文件存储"]
        B --> D["SQLite / FTS5"]
        B --> E["OCR / ASR / PDF / Video 解析 Worker"]
        B --> F["规则引擎"]
        B --> G["Routing Engine"]
        G --> H["Task Pipeline"]
        G --> I["Interest Pipeline"]
        G --> H2["Hybrid Pipeline"]
        E --> D
        F --> D
        H --> D
        I --> D
        H2 --> D
    end

    subgraph DECISION["Decision Runtime"]
        J["Decision Provider"]
        K["LLM Adapter"]
        J --> K
    end

    subgraph TOOLS["Tool Runtime"]
        T1["Tool Registry"]
        T2["Tool Executor"]
        T1 --> T2
    end

    H --> J
    I --> J
    H2 --> J
    J --> T1
    K --> L["第三方文本 LLM"]
    T2 --> M["本地 / 外部工具"]
```

## 3. 建议技术栈

### 3.1 客户端形态

推荐优先做桌面端，原因：

- 文件拖拽、图片/PDF/音频导入天然
- 本地视频导入和录屏导入顺手
- 本地模型调用和文件系统访问更顺手
- 对“本地优先”定位更一致

建议方案：

- `Tauri + React + TypeScript`

原因：

- 比 Electron 更轻
- 调用本地 Rust/CLI 能力方便
- 适合做本地数据库和文件处理编排

### 3.2 本地存储

- `SQLite`
- `FTS5` 做全文搜索
- 原始文件存本地目录
- 结构化 JSON 存库

建议目录结构：

- `data/assets/`
- `data/frames/`
- `data/thumbs/`
- `data/app.db`

### 3.3 OCR

可选：

- `PaddleOCR`
- `Tesseract` 作为后备

建议：

- 图片 OCR 用 PaddleOCR
- 对中文和截图场景更友好

### 3.4 ASR

可选：

- `faster-whisper`
- `whisper.cpp`

建议：

- 开发期优先 `faster-whisper`
- 若后续要更轻量部署，可评估 `whisper.cpp`
- 音频轨提取后的视频转写也复用同一 ASR 流程

### 3.5 视频解析

建议：

- 使用 `ffmpeg` 抽取音轨、关键帧和时间戳
- 音轨进入 ASR
- 关键帧进入 OCR
- 解析结果写回统一时间轴，便于后续检索和详情展示

边界建议：

- 首版只承接本地视频导入
- “从信任源单次导入”可在后续阶段加白名单和显式触发
- 不做通用平台抓取器

### 3.6 PDF 与文档解析

- `PyMuPDF`
- `pdfplumber`
- 扫描 PDF 回退到 OCR

### 3.7 本地 NLP / Embedding

MVP 可选，不是首发强依赖。

可选：

- `bge-small-zh` 或同类本地 embedding 模型
- 用于语义检索和主题聚类增强

### 3.8 LLM 层

使用第三方文本 LLM 处理：

- 摘要
- 分类
- 路由解释与路由辅助判断
- 结构化字段补全
- 多条记忆归纳
- 主题简报、值得跟进的方向和建议生成

关键限制：

- 只发送文本，不发送原始图片/PDF/音频/视频
- 对发送文本进行截断和脱敏

## 4. 模块拆分

### 4.1 Ingestion 模块

职责：

- 接收文本、图片、PDF、音频、视频
- 写入原始资产
- 触发解析流程

输出：

- `RawAsset`
- 初始任务状态

### 4.2 Extraction 模块

职责：

- OCR / ASR / PDF / Video 提取
- 统一为 `content_text`

输出：

- `ExtractionResult`
- 抽取文本

### 4.3 Routing 模块

职责：

- 基于规则、实体和来源信号判断 `task / interest / hybrid`
- 保存路由原因和置信度
- 允许用户修正后回写

### 4.4 Structuring 模块

职责：

- 规则抽取
- LLM 摘要、分类、实体补充
- 生成事务型或兴趣型默认工作表征
- 生成 `MemoryItem`

### 4.5 Indexing 模块

职责：

- 写入 SQLite
- 更新 FTS
- 更新筛选字段、模式字段和统计字段

### 4.6 Topic Engine

职责：

- 发现潜在项目或兴趣主题
- 关联已有主题
- 更新主题摘要和时间线

### 4.7 Insight Engine

职责：

- 运行规则扫描
- 生成提醒、承诺、截止、整理建议、主题简报建议和方向候选

### 4.8 Query Engine

职责：

- 解析用户查询
- 判断偏向事实找回还是主题概括
- 执行全文检索、结构化过滤、主题召回
- 返回带解释的结果

## 5. 关键技术流程

### 5.1 投喂流程

```mermaid
sequenceDiagram
    participant U as User
    participant UI as App UI
    participant ING as Ingestion
    participant EXT as Extraction
    participant RT as Routing
    participant ST as Structuring
    participant DB as SQLite
    participant IN as Insight Engine

    U->>UI: 上传图片/PDF/音频/视频/文本
    UI->>ING: 创建导入任务
    ING->>EXT: 调用对应解析器
    EXT->>RT: 返回统一文本和证据锚点
    RT->>ST: 输出 task / interest / hybrid
    ST->>DB: 写入记忆单元、实体、索引
    ST->>IN: 请求建议生成
    IN->>DB: 写入提醒/洞察
    DB->>UI: 返回反馈卡数据
```

### 5.2 搜索流程

1. 用户输入自然语言问题
2. Query Engine 拆分约束、关键词和查询意图
3. 执行 FTS 检索和结构化过滤
4. 如启用本地 embedding，则做重排
5. 按 `task / interest / hybrid` 组装返回结果
6. 返回条目、主题和匹配理由

### 5.3 主动建议流程

1. 新条目入库
2. 规则引擎扫描日期、金额、承诺语句、地址、联系人
3. Routing Engine 判断是事务建议、兴趣建议还是混合建议
4. Topic Engine 检查是否形成新主题
5. LLM 对候选建议进行压缩表达
6. 生成可执行建议卡片

## 6. LLM 调用边界

### 6.1 适合调用 LLM 的任务

- 摘要生成
- 分类建议
- 路由解释
- 多条材料生成项目摘要
- 从上下文中生成清单、提问单、主题简报或值得跟进的方向
- 对系统建议做自然语言表达

### 6.2 不适合完全依赖 LLM 的任务

- OCR
- ASR
- 日期/金额等基础识别
- 最终路由裁决
- 搜索主召回
- 删除、归档、状态同步

### 6.3 安全策略

每次调用前应构造一个最小上下文包：

- 当前内容的抽取文本或默认工作表征
- 必需的实体、证据锚点和主题摘要
- 同主题下近期主动投喂内容或 `trusted_import` 内容的少量摘要
- 有限数量相关记忆摘要

调用前可选步骤：

- 邮箱、手机号、证件号脱敏
- 过长文本裁剪
- 明确标记“禁止编造”
- 实时信息来源限制为用户主动投喂内容或显式导入内容，不默认联网抓取

## 7. 数据库建议

核心表：

- `raw_assets`
- `memory_items`
- `extraction_results`
- `entities`
- `topics`
- `memory_topic_links`
- `action_candidates`
- `insights`

辅助表：

- `user_feedback`
- `job_runs`
- `settings`
- `prompt_versions`

## 8. 服务边界建议

如果 MVP 追求快速落地，建议先做单体本地应用：

- 前端：React
- 本地命令或内嵌服务：OCR / ASR / Parser
- 本地数据库：SQLite
- 后台任务：应用内任务队列

先不要过早拆微服务。

## 9. 观测与调试

建议建立以下日志与调试能力：

- 每次导入任务状态
- 每次解析耗时
- 每次路由结果与用户纠正
- LLM 输入输出摘要
- 抽取与分类结果差异
- 用户纠正记录

这会直接影响后续 prompt 调整和规则修复效率。

## 10. 工程优先级建议

第一优先级：

- 输入链路
- 原始文件存储
- OCR / ASR / PDF / Video 解析
- 路由层
- SQLite 数据模型
- 首页与详情页

第二优先级：

- 搜索页
- 主题关联
- 提醒与建议页

第三优先级：

- 本地 embedding
- 高级聚类
- 周总结
- 个性化偏好学习
- 通用信任源下载器

## 11. 风险点

1. 本地 OCR/ASR 的质量波动会直接影响后续所有能力。
2. 本地视频解析质量会直接影响兴趣型内容的可用性。
3. 如果没有足够的结构化字段，搜索和建议都会发虚。
4. 如果建议都依赖 LLM，体验会慢且不稳定。
5. 如果路由不稳定，事务型和兴趣型内容都会被错误处理。
6. 如果首页展示方式不对，产品会迅速退化成文件桶。

## 12. 建议的首版工程切分

1. `ingestion`
- 文件导入、文本创建、原始资产存储

2. `extractors`
- OCR、ASR、PDF、Video

3. `routing`
- 事务/兴趣/混合判断与用户纠正

4. `memory-core`
- 数据模型、结构化、索引

5. `query`
- 搜索与过滤

6. `insight`
- 规则引擎、项目发现、建议卡片

7. `ui-shell`
- 首页、详情、搜索、主题、建议
