# `@tucky/contracts`

这个包是抽屉儿 MVP 的稳定契约层。

职责很简单：

- 收敛跨端共享的领域类型
- 收敛本地引擎的 API DTO
- 提供可以回归的示例 fixture

边界也很明确：

- 这里只放稳定的命名和字段，不放业务实现
- 这里只描述“数据长什么样”，不描述“怎么处理”
- 这里只服务 `contracts` 相关的 TS workspace 依赖

## 目录说明

- `src/shared.ts`：时间、分页、枚举、证据锚点等共享基础类型
- `src/domain.ts`：`RawAsset`、`MemoryItem`、`Topic`、`Insight`、`ActionCandidate`、`JobRun` 等领域对象
- `src/api.ts`：health、ingest、list/get/search 等 API DTO
- `src/index.ts`：统一导出入口
- `fixtures/mvp.domain.sample.json`：领域对象样例
- `fixtures/mvp.api.core.sample.json`：health、ingest、list 类 API 样例
- `fixtures/mvp.api.search.sample.json`：detail、search 类 API 样例

## 使用方式

```ts
import type { MemoryItem, SearchRequest } from "@tucky/contracts";
```

## 设计原则

- 领域层和 API 层分开，避免前端和引擎互相污染
- 字段命名优先跟随产品文档里的稳定语义
- 采用较保守的枚举集合，先覆盖 MVP，再逐步扩展
- 记忆、主题、洞察、动作建议之间用显式关系字段连接

## fixture 约定

- fixture 只放匿名化、可公开的示例
- fixture 里的字段名应和契约保持一致
- 新增字段时优先补 fixture，再补消费方测试
