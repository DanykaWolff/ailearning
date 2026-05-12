# API 接口契约

## 说明

`openapi.json` 是由后端 FastAPI 自动生成的，**不要手动修改**。

## 工作流

```bash
# 1. 确保后端正在运行
make dev-backend

# 2. 导出最新接口定义
make export-openapi

# 3. 生成前端类型
make gen-types    # → apps/admin-web/src/types/api.ts
make gen-dart     # → apps/mobile/lib/core/network/api/
```

## 文件说明

| 文件 | 来源 | 说明 |
|------|------|------|
| `openapi.json` | 自动生成 | FastAPI 导出的完整接口规范 |

## 在线文档

后端运行时可访问：
- Swagger UI：http://localhost:8000/docs
- ReDoc：http://localhost:8000/redoc
