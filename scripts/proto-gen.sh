#!/bin/bash
# 生成 Go 和 Python 的 gRPC 代码

set -e

PROTO_DIR="ai-service/proto"
GO_OUT="server/rpc"
PY_OUT="ai-service/app/generated"

mkdir -p $GO_OUT $PY_OUT

if [ -d "$PROTO_DIR" ] && [ "$(ls -A $PROTO_DIR/*.proto 2>/dev/null)" ]; then
    protoc --go_out=$GO_OUT --go-grpc_out=$GO_OUT \
           --python_out=$PY_OUT --grpc_python_out=$PY_OUT \
           -I$PROTO_DIR $PROTO_DIR/*.proto
    echo "✅ Proto files generated successfully!"
else
    echo "⚠️  No .proto files found in $PROTO_DIR"
fi
