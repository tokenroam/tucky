# 抽屉儿 MVP 执行方案

中文名：抽屉儿
英文名：Tucky

## 1. 这份文档解决什么问题

这份文档用于把当前产品目标、技术目标、上下文拆分和开发约束冻结下来，避免后续并行开发时范围漂移、依赖混乱、代码结构失控。

这不是按传统前后端团队分工写的，而是按 `videcoding` 上下文切分写的。每个上下文都应尽量独立推进，只通过稳定契约协作。

## 2. MVP 先冻结的产品目标

MVP 产品目标只保留以下 4 条：

1. 用户愿意持续主动投喂事务型内容和兴趣型内容。
2. 系统能把投喂内容稳定路由为 `task / interest / hybrid`，并明确解释为什么这样处理。
3. 用户能完成“投喂 -> 理解反馈 -> 搜索找回 -> 查看详情 -> 纠正结果”的闭环。
4. 系统至少打出 1 个明确 wow 时刻，例如项目/主题发现、截止提醒、清单生成或主题简报。

## 3. MVP 先冻结的技术目标

MVP 技术目标只保留以下 5 条：

1. 文本、图片、PDF、音频、视频五类输入打通统一入库流水线。
2. 原始资产先落盘，任务状态可恢复、可重试、可观测。
3. `Decision Runtime` 和 `Tool Runtime` 在 MVP 即独立出来，后续可替换为更成熟的 Agent 框架。
4. 多端共享一套核心引擎和一套契约，业务逻辑不能散落在各端。
5. 路由、结构化、检索、建议都必须可解释、可追溯、可人工纠正。

## 4. MVP 明确不做什么

MVP 阶段暂不做：

- 多端同步
- 通用平台抓取器
- 自动监听系统内容
- 重型 Agent 框架接管主流程
- 向量数据库
- 复杂知识图谱
- 深度个性化学习

## 5. 开发总原则

### 5.1 先契约，后并行

真正允许并行开发的前提，不是“大家同时写”，而是：

- 先冻结 `contracts`
- 先冻结状态机
- 先冻结上下文边界

否则表面并行，后面一定大规模返工。

### 5.2 单核心，多端消费

多端可以并行，但不允许每个端自己生长业务逻辑。

正确结构是：

- 一套核心引擎
- 一套契约
- 一套决策层
- 多个客户端分别做自己的输入和展示体验

### 5.3 上下文优先，不按传统职能切

每个上下文都要有：

- 明确 ownership 路径
- 明确输入输出契约
- 明确 fixture
- 明确 Definition of Done

## 6. 代码硬约束

### 6.1 文件长度

- 除非迫不得已，所有代码文件不得超过 `300` 行。
- 超过 `300` 行的文件必须在文件头用中文注释说明不能继续拆分的原因。
- 任何文件到 `250` 行左右就应主动拆分。

### 6.2 中文注释

- 中文注释必须高密度存在，不能出现“核心代码没有解释”的情况。
- 每个文件头必须说明：职责、边界、输入、输出、主要使用方。
- 每个导出对象、关键类型、复杂分支、状态转换、容错逻辑必须有中文注释。
- 注释必须解释功能、含义、面向的用户或调用方，以及为什么这样设计。

### 6.3 严格分层

- 依赖方向必须单向流动，不允许反向依赖。
- 不允许 UI 直连数据库。
- 不允许业务层直绑某家模型 SDK 的 tool call。
- 不允许把规则、路由、LLM、视图逻辑揉进一个文件或一个类。

## 7. `videcoding` 上下文拆分

### 7.1 Context A：Contracts Kernel

职责：

- 维护 OpenAPI、DTO、typed client、通用枚举、事件 schema
- 冻结跨端共享的数据契约

主要目录：

- `packages/contracts/`

输入：

- 产品字段定义
- 引擎接口设计

输出：

- 稳定的 API contract
- 供各端消费的 typed client

DoD：

- 引擎和客户端都能只依赖 contract 开发
- 字段改动能通过生成或校验第一时间暴露

### 7.2 Context B：Asset Pipeline

职责：

- 导入入口
- 原始文件落盘
- OCR / ASR / PDF / Video 解析
- 任务状态机与重试

主要目录：

- `apps/engine/src/tucky_engine/application/ingestion/`
- `apps/engine/src/tucky_engine/infrastructure/extractors/`
- `apps/engine/src/tucky_engine/workers/`

输入：

- 原始文本或文件

输出：

- `RawAsset`
- 抽取文本
- 证据锚点
- 任务状态

DoD：

- 五类输入都能进入统一流水线
- 失败任务可见、可重试、可恢复

### 7.3 Context C：Memory Core

职责：

- SQLite schema
- FTS 检索
- Memory / Topic / Insight 落库
- 查询解析和检索结果组织

主要目录：

- `apps/engine/src/tucky_engine/domain/`
- `apps/engine/src/tucky_engine/infrastructure/persistence/`
- `apps/engine/src/tucky_engine/application/query/`

输入：

- 抽取结果
- 路由结果
- 用户纠正

输出：

- 可检索记忆单元
- 主题和建议数据

DoD：

- 搜索结果可解释
- 详情页所需字段齐全
- 证据链可追溯

### 7.4 Context D：Decision & Tools

职责：

- `Decision Provider`
- `LLM Adapter`
- `Tool Registry`
- `Tool Executor`
- Prompt 版本管理

主要目录：

- `apps/engine/src/tucky_engine/application/decision/`
- `apps/engine/src/tucky_engine/infrastructure/llm/`
- `apps/engine/src/tucky_engine/infrastructure/tools/`
- `apps/engine/src/tucky_engine/prompts/`

输入：

- 路由候选
- 结构化上下文
- 可用工具清单

输出：

- 决策结果
- tool call 意图
- 自然语言解释

DoD：

- 不直绑任何单一 Agent 框架
- 能替换底层 LLM 或 agent runtime 而不改业务层
- 所有 tool call 都有统一 schema、超时、审计和错误包装

### 7.5 Context E：Desktop Experience

职责：

- 桌面端输入体验
- 投喂反馈卡
- 搜索页
- 详情页
- 主题页
- 建议页

主要目录：

- `apps/desktop/src/features/`

输入：

- typed client
- 查询结果
- 状态流

输出：

- 桌面端核心体验

DoD：

- 主闭环可跑通
- 用户能理解系统为什么这样路由和建议
- 不直连数据库和解析器

### 7.6 Context F：Companion Clients

职责：

- 其他端的轻入口和轻消费体验

边界：

- 只做快速投喂、搜索、主题浏览、建议查看这类轻能力
- 不自行实现业务核心

DoD：

- 只复用已有契约和已有引擎能力
- 不派生第二套规则、第二套状态机、第二套决策逻辑

## 8. 依赖关系冻结

允许的依赖方向：

- `desktop -> contracts`
- `companion clients -> contracts`
- `engine api -> application -> domain`
- `infrastructure -> domain abstraction`
- `decision runtime -> tool runtime abstraction`

不允许的依赖方向：

- `desktop -> engine persistence`
- `desktop -> extractors`
- `application -> concrete model sdk`
- `ui feature -> raw sql`
- `tool executor -> page state`

## 9. 并行推进顺序

### 9.1 第一波并行

先启动：

- Context A：Contracts Kernel
- Context B：Asset Pipeline
- Context E：Desktop Experience

原因：

- 契约先定，桌面主闭环才能稳。
- 输入链路先通，产品灵魂才能尽快可见。

### 9.2 第二波并行

在第一波稳定后启动：

- Context C：Memory Core
- Context D：Decision & Tools

原因：

- 这两块会大量依赖前面的状态机和契约，不宜盲开。

### 9.3 第三波并行

最后启动：

- Context F：Companion Clients

原因：

- 陪跑端不应该反过来定义核心架构。

## 10. 每周验收节奏

### 第 1 周

- 冻结 contracts
- 冻结状态机
- 起桌面端壳
- 跑通文本输入

### 第 2 周

- 图片 OCR
- PDF 解析
- 文件落盘
- 反馈卡可展示

### 第 3 周

- 音频转写
- 视频音轨和关键帧处理
- 详情页和任务状态

### 第 4 周

- 路由判断
- 搜索页
- Memory Core 第一版

### 第 5 周

- Topic / Insight
- 清单或主题简报
- 路由纠正与归档

### 第 6 周

- 稳定性修复
- 观测补齐
- 真实素材回归

## 11. 合并规则

- 每个上下文一个独立 worktree 或独立分支。
- 非 ownership 范围内的文件不直接修改，必要时先同步 contract 或抽象。
- `contracts` 变更必须优先合并并通知其他上下文。
- 所有跨上下文合并都必须附带中文说明，解释影响面。

## 12. Definition of Done 总标准

一个上下文完成，不是“代码能跑”就算结束，而必须同时满足：

- 契约稳定
- 注释完整
- 文件长度受控
- 分层依赖正确
- fixture 可回归
- 错误状态可解释
- 不把复杂度偷偷转嫁给别的上下文
