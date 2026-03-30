# Tucky

抽屉儿 / Tucky 的当前仓库已经包含：

- 产品与架构文档
- `apps/engine`：本地 FastAPI + SQLite MVP 引擎
- `apps/desktop`：React + Vite 的桌面端前端壳层
- `packages/contracts`：前后端共享契约骨架

## 文档入口

产品文档位于 [docs/product/README.md](./docs/product/README.md)。

## 本地运行

### 1. 启动引擎

```bash
cd apps/engine
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -e .
uvicorn tucky_engine.main:app --reload
```

### 2. 启动前端

```bash
cd apps/desktop
npm install
VITE_ENGINE_BASE_URL=http://127.0.0.1:8000 npm run dev
```

如果不传 `VITE_ENGINE_BASE_URL`，前端会自动回退到内置 mock 数据。

## 当前状态

已完成：

- 引擎最小闭环：health、文本投喂、文件占位投喂、列表、详情、搜索、主题、建议
- 前端壳层：首页、搜索、详情、主题、建议、设置
- 兼容模式：前端可在 mock 数据和真实引擎之间切换

尚未完成：

- OCR / ASR / PDF / Video 真实解析
- 更强的 LLM / Agent 决策层
- 真正的桌面壳整合（当前前端先以 Vite 运行）
