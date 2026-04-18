import asyncio
import logging

from app.generated import chat_service_pb2, chat_service_pb2_grpc
from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMError
from app.tts.client import TTSError, TTSClient
from app.tts.config import TTSConfig
from app.tts.splitter import SentenceSplitter

logger = logging.getLogger(__name__)

# Sentinel to signal the TTS worker to stop.
_TTS_DONE = None


class ChatServiceServicer(chat_service_pb2_grpc.ChatServiceServicer):
    """gRPC 服务：包装 DialogueEngine，暴露流式 ChatStream RPC。"""

    def __init__(self, dialogue_engine: DialogueEngine):
        self._engine = dialogue_engine

    async def _tts_worker(
        self,
        queue: asyncio.Queue,
        tts_client: TTSClient,
        voice_type: str,
        context,
    ) -> None:
        """Background task: synthesize sentences and stream audio back."""
        while True:
            sentence = await queue.get()
            if sentence is _TTS_DONE:
                break
            try:
                audio = await tts_client.synthesize(sentence, voice_type)
                await context.write(
                    chat_service_pb2.ChatResponse(sentence_text=sentence)
                )
                await context.write(
                    chat_service_pb2.ChatResponse(audio_chunk=audio)
                )
            except TTSError as e:
                logger.warning("TTS failed for sentence '%s': %s", sentence, e)
            except Exception:
                # Context cancelled (client disconnected) — exit silently.
                break

    async def ChatStream(self, request, context):
        history = [{"role": msg.role, "content": msg.content} for msg in request.history]
        tts_enabled = bool(request.voice_type)

        tts_queue: asyncio.Queue | None = None
        tts_task: asyncio.Task | None = None

        if tts_enabled:
            tts_client = TTSClient(TTSConfig())
            splitter = SentenceSplitter()
            tts_queue = asyncio.Queue()
            tts_task = asyncio.create_task(
                self._tts_worker(tts_queue, tts_client, request.voice_type, context)
            )

        try:
            async for chunk in self._engine.chat_stream(
                system_prompt=request.system_prompt,
                history=history,
                user_message=request.user_message,
            ):
                # Text chunk is always sent immediately — never blocked by TTS.
                await context.write(
                    chat_service_pb2.ChatResponse(chunk=chunk)
                )

                if tts_enabled:
                    sentences = splitter.add(chunk)
                    for sentence in sentences:
                        await tts_queue.put(sentence)

            # Flush remaining text in buffer
            if tts_enabled:
                remaining = splitter.flush()
                if remaining:
                    await tts_queue.put(remaining)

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
        finally:
            # Signal TTS worker to finish, then wait for it.
            if tts_task is not None:
                await tts_queue.put(_TTS_DONE)
                await tts_task
