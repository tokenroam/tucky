# Tucky Engine

这个目录承载抽屉儿的本地业务引擎。

当前版本目标：

- 提供可运行的 FastAPI + SQLite MVP 基线
- 支持文本投喂、文件投喂占位、列表、详情、搜索、主题、建议
- 为后续 `Decision Runtime` 和 `Tool Runtime` 演进留出稳定边界

本地运行：

```bash
python3 -m pip install --user fastapi uvicorn pydantic python-multipart pytest httpx
PYTHONPATH=apps/engine/src python3 -m uvicorn tucky_engine.main:app --reload
```

接口入口：

- `GET /api/health`
- `POST /api/ingest/text`
- `POST /api/ingest/file`
- `GET /api/memories`
- `GET /api/memories/{memory_id}`
- `GET /api/search`
- `GET /api/topics`
- `GET /api/insights`

