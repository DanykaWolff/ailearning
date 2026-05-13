#!/bin/bash
# 从 contracts/openapi.json 生成 TypeScript 类型
# 前置条件：已运行 export_openapi.sh

set -e

INPUT="contracts/openapi.json"
OUTPUT="apps/admin-web/src/types/api.ts"

if [ ! -f "$INPUT" ]; then
  echo "❌ 找不到 $INPUT，请先运行 task export-openapi"
  exit 1
fi

echo "⚙️  正在生成 TypeScript 类型..."
npx --yes openapi-typescript "$INPUT" -o "$OUTPUT"
echo "✅ 已生成 $OUTPUT"
