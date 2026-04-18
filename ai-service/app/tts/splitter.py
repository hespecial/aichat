from __future__ import annotations


class SentenceSplitter:
    """累积 LLM 文本流，按句子边界切分。"""

    SENTENCE_ENDINGS = set("。！？…；\n")

    def __init__(self) -> None:
        self._buffer = ""

    def add(self, chunk: str) -> list[str]:
        """追加一个文本 chunk，返回所有检测到的完整句子。"""
        self._buffer += chunk
        return self._split_buffer()

    def flush(self) -> str | None:
        """返回 buffer 中剩余的未完成文本（LLM 流结束时调用）。"""
        if not self._buffer:
            return None
        remaining = self._buffer
        self._buffer = ""
        return remaining

    def _split_buffer(self) -> list[str]:
        """扫描 buffer，按句末标点拆分为完整句子。"""
        sentences: list[str] = []
        while True:
            idx = -1
            for i, ch in enumerate(self._buffer):
                if ch in self.SENTENCE_ENDINGS:
                    idx = i
                    break
            if idx == -1:
                break
            sentence = self._buffer[: idx + 1]
            self._buffer = self._buffer[idx + 1 :]
            if sentence.strip():
                sentences.append(sentence)
        return sentences
