#!/bin/bash
# 启动本地开发环境

set -e

echo "🚀 启动基础设施..."
make infra

echo "⏳ 等待 MySQL 就绪..."
sleep 5

echo "🚀 启动应用服务..."

# 前端
cd web && npm run dev &
PID_WEB=$!

# 后端
cd ../server && go run main.go &
PID_SERVER=$!

# AI 服务
cd ../ai-service && uv run python -m app.main &
PID_AI=$!

cd ..

echo ""
echo "✅ 所有服务已启动:"
echo "   前端:      http://localhost:5173"
echo "   后端:      http://localhost:8000"
echo "   Adminer:   http://localhost:8080"
echo ""
echo "按 Ctrl+C 停止所有服务"

trap "kill $PID_WEB $PID_SERVER $PID_AI 2>/dev/null" EXIT
wait
