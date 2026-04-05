#!/bin/bash
# AI Chat API 测试脚本
# 使用方法: ./scripts/test_api.sh [test_name]

BASE_URL="http://localhost:8000/api/v1"
TOKEN=""

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试结果统计
PASS=0
FAIL=0

# 测试函数
test_case() {
    local name="$1"
    local method="$2"
    local path="$3"
    local data="$4"
    local expected_code="$5"
    local auth_header="$6"

    echo -e "${YELLOW}Test: $name${NC}"

    if [ -n "$data" ]; then
        if [ -n "$auth_header" ]; then
            response=$(curl -s -X $method "$BASE_URL$path" \
                -H "Content-Type: application/json" \
                -H "Authorization: Bearer $TOKEN" \
                -d "$data")
        else
            response=$(curl -s -X $method "$BASE_URL$path" \
                -H "Content-Type: application/json" \
                -d "$data")
        fi
    else
        if [ -n "$auth_header" ]; then
            response=$(curl -s -X $method "$BASE_URL$path" \
                -H "Authorization: Bearer $TOKEN")
        else
            response=$(curl -s -X $method "$BASE_URL$path")
        fi
    fi

    code=$(echo "$response" | grep -o '"code":[0-9]*' | grep -o '[0-9]*')

    if [ "$code" == "$expected_code" ]; then
        echo -e "  ${GREEN}✓ PASS${NC} (code=$code)"
        echo "  Response: $response"
        ((PASS++))
    else
        echo -e "  ${RED}✗ FAIL${NC} (expected=$expected_code, got=$code)"
        echo "  Response: $response"
        ((FAIL++))
    fi
    echo ""
}

# ==================== 注册接口测试 ====================
echo "=========================================="
echo "       注册接口测试 (POST /auth/register)"
echo "=========================================="

# 正常注册
test_case "正常注册" "POST" "/auth/register" \
    '{"username":"testuser_'$(date +%s)'","password":"123456","nickname":"测试用户"}' \
    "0"

# 用户名太短
test_case "用户名太短(2字符)" "POST" "/auth/register" \
    '{"username":"ab","password":"123456"}' \
    "1001"

# 用户名太长
test_case "用户名太长(21字符)" "POST" "/auth/register" \
    '{"username":"abcdefghijk123456789012","password":"123456"}' \
    "1001"

# 密码太短
test_case "密码太短(5字符)" "POST" "/auth/register" \
    '{"username":"testuser2","password":"12345"}' \
    "1001"

# 密码太长
test_case "密码太长(21字符)" "POST" "/auth/register" \
    '{"username":"testuser3","password":"123456789012345678901"}' \
    "1001"

# 空用户名
test_case "空用户名" "POST" "/auth/register" \
    '{"username":"","password":"123456"}' \
    "1001"

# 空密码
test_case "空密码" "POST" "/auth/register" \
    '{"username":"testuser4","password":""}' \
    "1001"

# ==================== 登录接口测试 ====================
echo "=========================================="
echo "       登录接口测试 (POST /auth/login)"
echo "=========================================="

# 先注册一个用户用于登录测试
curl -s -X POST "$BASE_URL/auth/register" \
    -H "Content-Type: application/json" \
    -d '{"username":"logintest","password":"123456","nickname":"登录测试"}' > /dev/null

# 正常登录
echo "=== 正常登录 ==="
response=$(curl -s -X POST "$BASE_URL/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"logintest","password":"123456"}')
echo "Response: $response"
TOKEN=$(echo "$response" | grep -o '"token":"[^"]*"' | grep -o 'eyJ[^"]*')
if [ -n "$TOKEN" ]; then
    echo -e "${GREEN}✓ 登录成功，Token 已保存${NC}"
    ((PASS++))
else
    echo -e "${RED}✗ 登录失败${NC}"
    ((FAIL++))
fi
echo ""

# 错误密码
test_case "错误密码" "POST" "/auth/login" \
    '{"username":"logintest","password":"wrongpassword"}' \
    "1003"

# 不存在的用户
test_case "不存在的用户" "POST" "/auth/login" \
    '{"username":"nonexistent","password":"123456"}' \
    "1003"

# 空用户名
test_case "空用户名登录" "POST" "/auth/login" \
    '{"username":"","password":"123456"}' \
    "1001"

# 空密码
test_case "空密码登录" "POST" "/auth/login" \
    '{"username":"logintest","password":""}' \
    "1001"

# ==================== 用户信息接口测试 ====================
echo "=========================================="
echo "     用户信息接口测试 (GET /auth/profile)"
echo "=========================================="

# 使用有效Token
echo "=== 有效Token获取用户信息 ==="
response=$(curl -s -X GET "$BASE_URL/auth/profile" \
    -H "Authorization: Bearer $TOKEN")
code=$(echo "$response" | grep -o '"code":[0-9]*' | grep -o '[0-9]*')
if [ "$code" == "0" ]; then
    echo -e "${GREEN}✓ PASS${NC}"
    echo "  Response: $response"
    ((PASS++))
else
    echo -e "${RED}✗ FAIL${NC}"
    echo "  Response: $response"
    ((FAIL++))
fi
echo ""

# 无Token
echo "=== 无Token访问 ==="
response=$(curl -s -w "\n%{http_code}" -X GET "$BASE_URL/auth/profile")
http_code=$(echo "$response" | tail -1)
if [ "$http_code" == "401" ]; then
    echo -e "${GREEN}✓ PASS${NC} (HTTP 401)"
    ((PASS++))
else
    echo -e "${RED}✗ FAIL${NC} (expected 401, got $http_code)"
    ((FAIL++))
fi
echo ""

# 无效Token
echo "=== 无效Token访问 ==="
response=$(curl -s -w "\n%{http_code}" -X GET "$BASE_URL/auth/profile" \
    -H "Authorization: Bearer invalid_token_12345")
http_code=$(echo "$response" | tail -1)
if [ "$http_code" == "401" ]; then
    echo -e "${GREEN}✓ PASS${NC} (HTTP 401)"
    ((PASS++))
else
    echo -e "${RED}✗ FAIL${NC} (expected 401, got $http_code)"
    ((FAIL++))
fi
echo ""

# ==================== 测试结果汇总 ====================
echo "=========================================="
echo "              测试结果汇总"
echo "=========================================="
echo -e "${GREEN}通过: $PASS${NC}"
echo -e "${RED}失败: $FAIL${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}所有测试通过! ✓${NC}"
    exit 0
else
    echo -e "${RED}有测试失败! ✗${NC}"
    exit 1
fi
