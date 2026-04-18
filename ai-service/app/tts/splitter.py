from __future__ import annotations

import re


class SentenceSplitter:
    """累积 LLM 文本流，按句子边界切分。"""

    SENTENCE_ENDINGS = set("。！？…；\n")
    MIN_CJK_LENGTH = 30  # 中文字符不足此数不分句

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

    @staticmethod
    def _cjk_char_count(text: str) -> int:
        """统计文本中的 CJK 字符数量。"""
        return len(re.findall(r'[\u4e00-\u9fff\u3400-\u4dbf]', text))

    def _split_buffer(self) -> list[str]:
        """扫描 buffer，按句末标点拆分。累积到≥15中文字后才切分。"""
        sentences: list[str] = []
        start = 0
        while start < len(self._buffer):
            idx = -1
            for i in range(start, len(self._buffer)):
                if self._buffer[i] in self.SENTENCE_ENDINGS:
                    idx = i
                    break
            if idx == -1:
                break
            candidate = self._buffer[: idx + 1]
            if self._cjk_char_count(candidate) < self.MIN_CJK_LENGTH:
                # 从头累积的字数还不够，继续往后找下一个标点
                start = idx + 1
                continue
            self._buffer = self._buffer[idx + 1 :]
            if candidate.strip():
                sentences.append(candidate)
            start = 0  # 重置搜索起点
        return sentences
