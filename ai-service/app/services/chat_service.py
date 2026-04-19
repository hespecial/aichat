import logging

from app.generated import chat_service_pb2, chat_service_pb2_grpc
from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMError
from app.tools.registry import set_tool_context
from app.tts.client import TTSError, TTSClient
from app.tts.config import TTSConfig
from app.tts.splitter import SentenceSplitter

logger = logging.getLogger(__name__)


class ChatServiceServicer(chat_service_pb2_grpc.ChatServiceServicer):
    """gRPC 服务：包装 DialogueEngine，暴露流式 ChatStream RPC。"""

    def __init__(self, dialogue_engine: DialogueEngine):
        self._engine = dialogue_engine

    async def ChatStream(self, request, context):
        history = [{"role": msg.role, "content": msg.content} for msg in request.history]
        tts_enabled = bool(request.voice_type)
        skills = [{"name": s.name, "id": s.id, "desc": s.desc} for s in request.skills] if request.skills else None

        # 设置工具上下文（供推演等需要 user_id 的工具使用）
        if request.user_id and request.current_character_id:
            set_tool_context(request.user_id, request.current_character_id)

        if tts_enabled:
            tts_client = TTSClient(TTSConfig())
            splitter = SentenceSplitter()

        try:
            async for chunk in self._engine.chat_stream(
                system_prompt=request.system_prompt,
                history=history,
                user_message=request.user_message,
                skills=skills,
            ):
                await context.write(
                    chat_service_pb2.ChatResponse(chunk=chunk)
                )

                if tts_enabled:
                    sentences = splitter.add(chunk)
                    for sentence in sentences:
                        try:
                            audio = await tts_client.synthesize(sentence, request.voice_type)
                            await context.write(
                                chat_service_pb2.ChatResponse(sentence_text=sentence)
                            )
                            await context.write(
                                chat_service_pb2.ChatResponse(audio_chunk=audio)
                            )
                        except TTSError as e:
                            logger.warning("TTS failed for sentence '%s': %s", sentence, e)

            # Flush remaining text in buffer
            if tts_enabled:
                remaining = splitter.flush()
                if remaining:
                    try:
                        audio = await tts_client.synthesize(remaining, request.voice_type)
                        await context.write(
                            chat_service_pb2.ChatResponse(sentence_text=remaining)
                        )
                        await context.write(
                            chat_service_pb2.ChatResponse(audio_chunk=audio)
                        )
                    except TTSError as e:
                        logger.warning("TTS failed for remaining text '%s': %s", remaining, e)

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
