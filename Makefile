.PHONY: infra infra-down infra-logs init-db reset-db deps build clean install-uv help test-api dev dev-stop

# 默认目标
help:
	@echo "AI Chat - 常用命令"
	@echo ""
	@echo "基础设施:"
	@echo "  make infra        启动 MySQL + Redis + Adminer"
	@echo "  make infra-down   停止基础设施"
	@echo "  make infra-logs   查看基础设施日志"
	@echo "  make init-db      初始化数据库（首次启动自动执行）"
	@echo "  make reset-db     重置数据库（删除所有数据）"
	@echo ""
	@echo "依赖:"
	@echo "  make deps         安装所有依赖"
	@echo "  make install-uv   安装 uv 包管理器"
	@echo ""
	@echo "开发:"
	@echo "  make dev          一键启动前后端开发服务"
	@echo "  make dev-stop     停止所有开发服务"
	@echo "  make dev-web      仅启动前端 (http://localhost:5173)"
	@echo "  make dev-server   仅启动后端 (http://localhost:8000)"
	@echo "  make dev-ai       启动 AI 服务"
	@echo ""
	@echo "测试:"
	@echo "  make test-api     运行 API 测试脚本"
	@echo ""
	@echo "构建:"
	@echo "  make proto        生成 protobuf 文件"
	@echo "  make build        构建所有服务"
	@echo "  make clean        清理构建产物"

# 安装 uv（如果未安装）
install-uv:
	@command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | sh

# 启动基础设施（MySQL + Redis）
infra:
	docker-compose -f deploy/docker-compose.infra.yaml up -d
	@echo "✅ 基础设施启动完成"
	@echo "   MySQL:   localhost:3306 (root/123456)"
	@echo "   Redis:   localhost:6379"

# 停止基础设施
infra-down:
	docker-compose -f deploy/docker-compose.infra.yaml down
	@echo "✅ 基础设施已停止"

# 查看基础设施日志
infra-logs:
	docker-compose -f deploy/docker-compose.infra.yaml logs -f

# 初始化数据库
init-db:
	./deploy/sql/init_db.sh

# 重置数据库（警告：删除所有数据）
reset-db:
	./deploy/sql/reset_db.sh

# 生成 protobuf
proto:
	./scripts/proto-gen.sh

# 安装依赖
deps: install-uv
	cd web && npm install
	cd server && go mod download
	cd ai-service && uv sync
	@echo "✅ 所有依赖安装完成"

# 一键启动全部开发服务
dev:
	@echo "🚀 启动全部开发服务..."
	@make infra 2>/dev/null || true
	@echo "启动 AI 服务 (gRPC :50051)..."
	@cd ai-service && uv run python -m app.main &
	@sleep 1
	@echo "启动后端服务 (http://localhost:8000)..."
	@cd server && go run aichat.go -f etc/aichat.yaml &
	@sleep 2
	@echo "启动前端服务 (http://localhost:5173)..."
	@cd web && npm run dev

# 一键停止所有开发服务
dev-stop:
	@echo "🛑 停止所有开发服务..."
	@lsof -ti:8000 | xargs kill -9 2>/dev/null || true
	@lsof -ti:5173 | xargs kill -9 2>/dev/null || true
	@lsof -ti:50051 | xargs kill -9 2>/dev/null || true
	@pkill -f "aichat" 2>/dev/null || true
	@pkill -f "vite" 2>/dev/null || true
	@pkill -f "app.main" 2>/dev/null || true
	@echo "✅ 所有服务已停止"

# 单独启动
dev-web:
	cd web && npm run dev

dev-server:
	cd server && go run main.go -f etc/aichat.yaml

dev-ai:
	cd ai-service && uv run python -m app.main

# 测试命令
test-api:
	./server/scripts/test_api.sh

# Python 相关命令
py-dev:
	cd ai-service && uv run python -m app.main

py-test:
	cd ai-service && uv run pytest

py-lint:
	cd ai-service && uv run ruff check app/

# 构建
build:
	cd web && npm run build
	cd server && go build -o bin/server main.go

# 清理
clean:
	rm -rf web/dist server/bin
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
