"""AI Chat Service — gRPC 服务器 + 交互式测试入口"""
import argparse
import asyncio

from grpc import aio

from app.core.dialogue_engine import DialogueEngine
from app.generated import chat_service_pb2_grpc
from app.llm import LLMClient, LLMConfig
from app.services.chat_service import ChatServiceServicer


async def serve_grpc(port: int = 50051):
    """启动 gRPC 服务器。"""
    config = LLMConfig()
    client = LLMClient(config)
    engine = DialogueEngine(client)

    server = aio.server()
    chat_service_pb2_grpc.add_ChatServiceServicer_to_server(
        ChatServiceServicer(engine), server,
    )
    server.add_insecure_port(f"[::]:{port}")
    await server.start()
    print(f"gRPC server started on port {port}")
    await server.wait_for_termination()


async def interactive_chat():
    """交互式命令行测试：输入消息 → 流式打印回复。"""
    config = LLMConfig()
    client = LLMClient(config)

    system_prompt = "你是一个友好的AI助手，请用中文回复。"

    print(f"模型: {config.model}")
    print(f"接口: {config.base_url}")
    print("输入消息开始对话，输入 quit 退出\n")

    history: list[dict] = []

    while True:
        try:
            user_input = input("你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue
        if user_input.lower() == "quit":
            print("再见！")
            break

        messages = (
            [{"role": "system", "content": system_prompt}]
            + history[-20:]
            + [{"role": "user", "content": user_input}]
        )

        print("AI: ", end="", flush=True)
        full_response = ""
        try:
            async for chunk in client.chat_stream(messages):
                print(chunk, end="", flush=True)
                full_response += chunk
            print()
        except Exception as e:
            print(f"\n[错误] {e}")
            continue

        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": full_response})


def main():
    parser = argparse.ArgumentParser(description="AI Chat Service")
    parser.add_argument("--test", action="store_true", help="运行交互式命令行测试")
    parser.add_argument("--port", type=int, default=50051, help="gRPC 服务端口")
    args = parser.parse_args()

    if args.test:
        asyncio.run(interactive_chat())
    else:
        asyncio.run(serve_grpc(args.port))


if __name__ == "__main__":
    main()
