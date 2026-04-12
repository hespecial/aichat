"""AI Chat Service 入口 — LLM 交互式测试"""
import asyncio

from app.llm import LLMClient, LLMConfig


async def interactive_chat():
    """交互式命令行测试：输入消息 → 流式打印回复"""
    config = LLMConfig()  # pydantic-settings 自动加载 .env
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

        messages = [{"role": "system", "content": system_prompt}] + history[-20:] + [{"role": "user", "content": user_input}]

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
    asyncio.run(interactive_chat())


if __name__ == "__main__":
    main()
