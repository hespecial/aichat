#!/bin/bash
# 数据库初始化脚本
# 用于首次部署或重置数据库

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TABLES_DIR="$SCRIPT_DIR/tables"
SEEDS_DIR="$SCRIPT_DIR/seeds"

# 数据库连接信息
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_PASS="${DB_PASS:-123456}"
DB_NAME="${DB_NAME:-ai_chat}"

echo "=========================================="
echo "  AI Chat 数据库初始化"
echo "=========================================="
echo ""
echo "数据库: $DB_HOST:$DB_PORT/$DB_NAME"
echo ""

# 检查 MySQL 容器是否运行
if ! docker ps | grep -q ai-chat-mysql; then
    echo "❌ MySQL 容器未运行"
    echo "   请先执行: make infra"
    exit 1
fi

# 创建数据库
echo ">>> 创建数据库..."
docker exec -i ai-chat-mysql mysql -u"$DB_USER" -p"$DB_PASS" -e "
CREATE DATABASE IF NOT EXISTS $DB_NAME
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;
"

# 创建表
echo ">>> 创建表结构..."
for sql_file in "$TABLES_DIR"/*.sql; do
    if [ -f "$sql_file" ]; then
        table_name=$(basename "$sql_file" .sql)
        echo "    - $table_name"
        docker exec -i ai-chat-mysql mysql -u"$DB_USER" -p"$DB_PASS" --default-character-set=utf8mb4 "$DB_NAME" < "$sql_file"
    fi
done

# 导入种子数据
echo ">>> 导入种子数据..."
for sql_file in "$SEEDS_DIR"/*.sql; do
    if [ -f "$sql_file" ]; then
        seed_name=$(basename "$sql_file" .sql)
        echo "    - $seed_name"
        docker exec -i ai-chat-mysql mysql -u"$DB_USER" -p"$DB_PASS" --default-character-set=utf8mb4 "$DB_NAME" < "$sql_file"
    fi
done

echo ""
echo "✅ 数据库初始化完成!"
