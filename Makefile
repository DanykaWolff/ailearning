.PHONY: help dev-backend dev-web migrate migrate-down migrate-create \
        export-openapi gen-types gen-dart build deploy

BACKEND_VENV = apps/backend/.venv/Scripts

# ===========================
# 开发服务器
# ===========================
dev-backend:
	cd apps/backend && .venv/Scripts/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	cd apps/admin-web && npm run dev

# ===========================
# 数据库迁移
# ===========================
migrate:
	cd apps/backend && .venv/Scripts/alembic upgrade head

migrate-down:
	cd apps/backend && .venv/Scripts/alembic downgrade -1

migrate-create:
	@read -p "迁移描述: " name; \
	cd apps/backend && .venv/Scripts/alembic revision --autogenerate -m "$$name"

# ===========================
# 接口契约同步
# ===========================
export-openapi:
	curl -sf http://localhost:8000/openapi.json > contracts/openapi.json
	@echo "✅ contracts/openapi.json 已更新"

gen-types:
	npx openapi-typescript contracts/openapi.json \
	  -o apps/admin-web/src/types/api.ts
	@echo "✅ TypeScript 类型已生成"

gen-dart:
	cd apps/mobile && dart run build_runner build --delete-conflicting-outputs
	@echo "✅ Dart 模型已生成"

# ===========================
# 部署
# ===========================
build:
	docker build -t eduplay-backend ./apps/backend

deploy:
	docker compose -f infra/docker-compose.yml up -d

# ===========================
# 帮助
# ===========================
help:
	@echo ""
	@echo "EduPlay Makefile 命令："
	@echo ""
	@echo "  开发（需要 git bash / make）"
	@echo "    make dev-backend      启动后端 (port 8000)"
	@echo "    make dev-web          启动管理后台 (port 3000)"
	@echo ""
	@echo "  数据库"
	@echo "    make migrate          执行迁移"
	@echo "    make migrate-down     回滚上一次迁移"
	@echo "    make migrate-create   创建新迁移文件"
	@echo ""
	@echo "  接口契约"
	@echo "    make export-openapi   导出 OpenAPI JSON"
	@echo "    make gen-types        生成 TS 类型"
	@echo "    make gen-dart         生成 Dart 模型"
	@echo ""
	@echo "  部署"
	@echo "    make build            构建 Docker 镜像"
	@echo "    make deploy           启动生产服务"
	@echo ""
	@echo "  Windows PowerShell 直接运行（不用 make）："
	@echo "    apps/backend/.venv/Scripts/uvicorn app.main:app --reload"
	@echo "    apps/backend/.venv/Scripts/alembic upgrade head"
	@echo ""
