#!/bin/bash
# 从运行中的 FastAPI 后端导出 OpenAPI JSON
# 前置条件：后端已启动。新工作流优先使用 `task export-openapi`

set -e

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
OUTPUT="contracts/openapi.json"

echo "📡 正在从 $BACKEND_URL/openapi.json 获取接口定义..."

curl -sf "$BACKEND_URL/openapi.json" -o "$OUTPUT"

echo "✅ 已保存到 $OUTPUT"
echo "   现在可以运行 task gen-types 和 task gen-dart"
