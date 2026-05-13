# 工具脚本说明

| 脚本 | 用途 | 使用方式 |
|------|------|---------|
| `export_openapi.sh` | 从运行中的后端导出 OpenAPI JSON（旧脚本，优先使用 Taskfile） | `task export-openapi` |
| `gen_types.sh` | 生成 TypeScript 类型（Admin Web，旧脚本，优先使用 Taskfile） | `task gen-types` |
| `gen_dart.sh` | 生成 Dart 模型（Mobile，旧脚本，优先使用 Taskfile） | `task gen-dart` |

## 前置条件

- `export_openapi.sh`：需要后端服务正在运行（`task dev-backend`）
- `gen_types.sh`：需要 Node.js 和 npx
- `gen_dart.sh`：需要 Flutter SDK 和 dart

## 推荐工作流

```bash
# 1. 导出契约
task export-openapi

# 2. 生成各端类型
task gen-types   # 生成 TS 客户端
task gen-dart    # 生成 Dart 客户端
```
