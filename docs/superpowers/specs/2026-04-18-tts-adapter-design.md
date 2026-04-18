# Phase 4.1 — TTS 适配层设计

> 日期：2026-04-18
> 状态：已审核
> 范围：ai-service TTS 模块（不含 Go 后端 SSE 变更和前端音频播放）

## 1. 概述

在 ai-service 内新增 TTS（Text-to-Speech）模块，实现**句级流式语音合成**。LLM 输出的文本按句子边界切分，每个完整句子调用七牛云 WSS TTS API 合成 MP3 音频，通过现有 ChatStream gRPC 流返回给 Go 后端。

## 2. 设计决策

| 决策项 | 选择 | 理由 |
|--------|------|------|
| TTS 模式 | 句级流式 | 首句语音延迟 ~1-2s，语音自然边界 |
| 集成方式 | 复用 ChatStream gRPC | 单连接，前端实现简单 |
| 架构方案 | Servicer 层叠加 | 不改动 DialogueEngine，遵循现有分层模式 |
| 音频格式 | MP3 | 七牛默认支持，浏览器原生支持 |
| TTS 提供商 | 七牛云 WSS TTS | 数据库音色数据已使用 qiniu_* 标识 |

## 3. 模块结构

```
ai-service/app/tts/
├── __init__.py          # 导出 TTSClient, TTSConfig, SentenceSplitter
├── config.py            # TTSConfig: pydantic-settings
├── client.py            # TTSClient: 七牛 WSS TTS 封装
└── splitter.py          # SentenceSplitter: 句级切分
```

依赖变更：`pyproject.toml` 新增 `websockets` 库。

## 4. TTSConfig

```python
class TTSConfig(BaseSettings):
    base_url: str = "qnaigc.com"         # 七牛 WSS 主机
    api_key: str                          # API 密钥
    encoding: str = "mp3"                 # 音频编码
    speed_ratio: float = 1.0              # 语速倍率

    model_config = SettingsConfigDict(env_prefix="TTS_", env_file=".env")
```

`.env` 新增：
```
TTS_BASE_URL=qnaigc.com
TTS_API_KEY=xxx
TTS_ENCODING=mp3
TTS_SPEED_RATIO=1.0
```

## 5. TTSClient

```python
class TTSClient:
    """七牛云 WSS TTS 客户端。"""

    def __init__(self, config: TTSConfig):
        self._config = config

    async def synthesize(self, text: str, voice_type: str) -> bytes:
        """
        将文本合成为 MP3 音频。

        Args:
            text: 完整句子文本
            voice_type: 音色标识（如 "qiniu_zh_male_gzjjxb"）

        Returns:
            MP3 二进制数据

        Raises:
            TTSError: 合成失败（含 retryable 标记）
        """
```

**WSS 协议流程：**
1. 构建 `wss://{base_url}/v1/voice/tts` URL
2. 发送 JSON payload：`{"audio": {"voice_type": ..., "encoding": "mp3", "speed_ratio": 1.0}, "request": {"text": ...}}`
3. 循环读取 `RelayTTSResponse`，base64 解码 `data` 字段
4. 拼接所有分片，`sequence < 0` 时结束
5. 返回完整 MP3 bytes

**错误处理：**
- 封装为 `TTSError`，带 `retryable: bool` 标记
- 网络错误标记为 retryable
- API 业务错误（如无效 voice_type）标记为非 retryable

## 6. SentenceSplitter

```python
class SentenceSplitter:
    """累积 LLM 文本流，按句子边界切分。"""

    SENTENCE_ENDINGS = set('。！？…；\n')

    def __init__(self):
        self._buffer = ""

    def add(self, chunk: str) -> list[str]:
        """
        追加一个文本 chunk，返回所有检测到的完整句子。

        可能返回 0-N 个句子。一个 chunk 可能包含多个句子，
        也可能需要多个 chunk 才形成一个完整句子。
        """

    def flush(self) -> str | None:
        """
        返回 buffer 中剩余的未完成文本（LLM 流结束时调用）。
        """
```

**切分逻辑：**
1. chunk 拼入 buffer
2. 从左向右扫描 buffer，找到最后一个句末标点的位置
3. 截取该位置之前的文本，按句末标点拆分为完整句子
4. 保留剩余文本在 buffer 中
5. 返回句子列表（strip 后非空）

## 7. gRPC Proto 扩展

```protobuf
// chat_service.proto — 仅列出变更部分

message ChatRequest {
  string system_prompt = 1;
  repeated Message history = 2;
  string user_message = 3;
  string voice_type = 4;      // 新增：音色标识，空则不生成音频
}

message ChatResponse {
  oneof payload {
    string chunk = 1;           // LLM 文本 chunk
    string error = 2;
    bytes audio_chunk = 3;      // 新增：完整句子的 MP3 音频
    string sentence_text = 4;   // 新增：对应的句子原文
  }
}
```

**向后兼容：** 新增字段使用新 field number，voice_type 为空时行为与之前完全一致。

## 8. ChatServiceServicer 改造

```python
async def ChatStream(self, request, context):
    # 初始化 DialogueEngine（不变）
    dialogue_engine = DialogueEngine(llm_client)
    messages = build_messages(request.system_prompt, request.history, request.user_message)

    # TTS 可选叠加层
    tts_enabled = bool(request.voice_type)
    if tts_enabled:
        tts_client = TTSClient(tts_config)
        splitter = SentenceSplitter()

    async for chunk in dialogue_engine.chat_stream(messages):
        # 始终返回文本 chunk
        yield ChatResponse(chunk=chunk)

        # TTS 叠加：累积句子 → 合成音频
        if tts_enabled:
            sentences = splitter.add(chunk)
            for sentence in sentences:
                try:
                    audio = await tts_client.synthesize(sentence, request.voice_type)
                    yield ChatResponse(audio_chunk=audio, sentence_text=sentence)
                except TTSError as e:
                    logging.error(f"TTS failed for sentence: {e}")
                    # TTS 失败不影响文本流，跳过该句音频

    # 流结束，flush 剩余文本
    if tts_enabled:
        remaining = splitter.flush()
        if remaining:
            try:
                audio = await tts_client.synthesize(remaining, request.voice_type)
                yield ChatResponse(audio_chunk=audio, sentence_text=remaining)
            except TTSError as e:
                logging.error(f"TTS failed for remaining text: {e}")
```

**关键设计：**
- TTS 是可选功能，voice_type 为空时完全不加载 TTSClient/Splitter
- 文本 chunk 始终先返回，音频异步跟进
- 错误隔离：TTS 失败不影响文本流

## 9. 数据流全貌

```
用户消息
  → Go 后端查询 character.voice_id → voice.type
  → gRPC ChatRequest(voice_type="qiniu_zh_male_gzjjxb")
    → ai-service ChatStream:
      → DialogueEngine.chat_stream() → LLM 逐字输出
        → yield ChatResponse(chunk="你")
        → yield ChatResponse(chunk="好")
        → yield ChatResponse(chunk="，")
        → yield ChatResponse(chunk="我")
        → yield ChatResponse(chunk="是")
        → yield ChatResponse(chunk="李")
        → yield ChatResponse(chunk="白")
        → yield ChatResponse(chunk="。")
        → SentenceSplitter 检测到 "。" → 完整句子 "你好，我是李白。"
        → TTSClient.synthesize("你好，我是李白。", "qiniu_zh_male_gzjjxb")
        → yield ChatResponse(audio_chunk=<MP3 bytes>, sentence_text="你好，我是李白。")
        → ... 继续下一句 ...
  → Go 后端 SSE 推送：
    → event: message, data: "你"
    → event: message, data: "好"
    → ...
    → event: audio, data: "<base64 mp3>"
    → event: sentence, data: "你好，我是李白。"
```

## 10. Go 后端 SSE 变更（本阶段仅说明，不在实现范围）

**chat_stream_logic.go 需要改造：**
1. 查询 character.voice_id → voice.type
2. gRPC 请求新增 voice_type 字段
3. SSE 新增事件类型：`event: audio`（base64 编码 MP3）、`event: sentence`（句子原文）

**这部分属于 Phase 4.2 的范围。**

## 11. 测试策略

| 模块 | 测试类型 | 测试内容 |
|------|---------|---------|
| `splitter.py` | 单元测试 | 空输入、单句、多句、无句号、中英混合、连续标点 |
| `client.py` | 单元测试 | mock WebSocket，测试 payload 构建、分片拼接、错误处理 |
| `chat_service.py` | 集成测试 | mock TTSClient，验证文本流+音频流交织顺序和错误隔离 |
| E2E | 手动测试 | 完整链路验证（需七牛 API Key） |

## 12. 范围边界

**本阶段实现：**
- `app/tts/` 新模块（config + client + splitter）
- Proto 扩展（ChatRequest.voice_type + ChatResponse.audio_chunk/sentence_text）
- ChatServiceServicer 改造（TTS 可选叠加层）
- 单元测试 + 集成测试

**不在本阶段：**
- Go 后端 SSE 变更（Phase 4.2 范围，需改 chat_stream_logic.go + 新增 voice model）
- 前端音频播放（Phase 4.3 范围）
- STT 语音识别（Phase 4.2 范围，独立模块）
