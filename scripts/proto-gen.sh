#!/bin/bash
# 生成 Go 和 Python 的 gRPC 代码

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

PROTO_DIR="ai-service/proto"
GO_OUT="server/rpc"
PY_OUT="ai-service/app/generated"

mkdir -p $GO_OUT $PY_OUT

if [ -d "$PROTO_DIR" ] && [ "$(ls -A $PROTO_DIR/*.proto 2>/dev/null)" ]; then
    # 生成 Go 代码
    protoc --go_out=$GO_OUT --go_opt=paths=source_relative \
           --go-grpc_out=$GO_OUT --go-grpc_opt=paths=source_relative \
           -I$PROTO_DIR $PROTO_DIR/*.proto

    # 生成 Python 代码（使用 grpc_tools 以兼容所有环境）
    python3 -m grpc_tools.protoc \
           --python_out=$PY_OUT --grpc_python_out=$PY_OUT \
           -I$PROTO_DIR $PROTO_DIR/*.proto

    # 创建 __init__.py
    touch $PY_OUT/__init__.py

    # 修复 Python gRPC 生成代码的 import（使用相对导入）
    for f in $PY_OUT/*_grpc.py; do
        if [ -f "$f" ]; then
            sed -i.bak 's/^import \([a-z_]*\)_pb2/from . import \1_pb2/' "$f" && rm -f "${f}.bak"
        fi
    done

    echo "✅ Proto files generated successfully!"
else
    echo "⚠️  No .proto files found in $PROTO_DIR"
fi
