# API 接口契约

## 说明

`openapi.json` 是由后端 FastAPI 自动生成的，**不要手动修改**。

## 工作流

```bash
# 1. 导出最新接口定义（无需手动启动后端）
task export-openapi

# 2. 生成前端和移动端客户端
task gen-types
task gen-dart
```

## 文件说明

| 文件 | 来源 | 说明 |
|------|------|------|
| `openapi.json` | 自动生成 | FastAPI 应用导出的完整接口规范 |

## 在线文档

后端运行时可访问：
- Swagger UI：http://localhost:8000/docs
- ReDoc：http://localhost:8000/redoc
