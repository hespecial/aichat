import logging

from app.generated import chat_service_pb2, chat_service_pb2_grpc
from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMError

logger = logging.getLogger(__name__)


class ChatServiceServicer(chat_service_pb2_grpc.ChatServiceServicer):
    """gRPC 服务：包装 DialogueEngine，暴露流式 ChatStream RPC。"""

    def __init__(self, dialogue_engine: DialogueEngine):
        self._engine = dialogue_engine

    async def ChatStream(self, request, context):
        history = [{"role": msg.role, "content": msg.content} for msg in request.history]
        try:
            async for chunk in self._engine.chat_stream(
                system_prompt=request.system_prompt,
                history=history,
                user_message=request.user_message,
            ):
                await context.write(
                    chat_service_pb2.ChatResponse(chunk=chunk)
                )
        except LLMError as e:
            logger.warning("LLM error in ChatStream: %s", e)
            await context.write(
                chat_service_pb2.ChatResponse(error=str(e))
            )
        except Exception as e:
            logger.exception("Unexpected error in ChatStream")
            await context.write(
                chat_service_pb2.ChatResponse(error=f"内部错误: {e}")
            )
