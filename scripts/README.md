# 工具脚本说明

| 脚本 | 用途 | 使用方式 |
|------|------|---------|
| `export_openapi.sh` | 从运行中的后端导出 OpenAPI JSON | `make export-openapi` |
| `gen_types.sh` | 生成 TypeScript 类型（Admin Web） | `make gen-types` |
| `gen_dart.sh` | 生成 Dart 模型（Mobile） | `make gen-dart` |

## 前置条件

- `export_openapi.sh`：需要后端服务正在运行（`make dev-backend`）
- `gen_types.sh`：需要 Node.js 和 npx
- `gen_dart.sh`：需要 Flutter SDK 和 dart

## 推荐工作流

```bash
# 1. 启动后端
make dev-backend

# 2. 待后端就绪后，在另一个终端执行
make export-openapi

# 3. 生成各端类型
make gen-types   # 生成 TS 类型
make gen-dart    # 生成 Dart 模型
```
