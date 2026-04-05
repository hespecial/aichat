#!/bin/bash
# 数据库重置脚本
# 警告: 此脚本会删除所有数据并重新初始化

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SQL_FILE="$SCRIPT_DIR/init.sql"

echo "=========================================="
echo "  AI Chat 数据库重置"
echo "=========================================="
echo ""
echo "⚠️  警告: 此操作将删除所有现有数据!"
echo ""
read -p "确认要重置数据库吗? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "已取消操作"
    exit 0
fi

echo ""
echo "正在重置数据库..."

# 检查容器是否运行
if ! docker ps | grep -q ai-chat-mysql; then
    echo "❌ MySQL 容器未运行，请先执行: make infra"
    exit 1
fi

# 执行重置
docker exec -i ai-chat-mysql mysql -uroot -p123456 -e "
DROP DATABASE IF EXISTS ai_chat;
CREATE DATABASE ai_chat DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_unicode_ci;
"

docker exec -i ai-chat-mysql mysql -uroot -p123456 ai_chat < "$SQL_FILE"

echo ""
echo "✅ 数据库重置完成!"
echo ""
