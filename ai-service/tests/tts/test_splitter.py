from app.tts.splitter import SentenceSplitter


def test_single_sentence_ending():
    """单个句号结尾的句子"""
    s = SentenceSplitter()
    result = s.add("你好。")
    assert result == ["你好。"]
    assert s.flush() is None


def test_no_ending():
    """没有句末标点，累积在 buffer 中"""
    s = SentenceSplitter()
    result = s.add("你好")
    assert result == []
    result = s.add("世界")
    assert result == []
    assert s.flush() == "你好世界"


def test_multiple_chunks_one_sentence():
    """多个 chunk 组成一个句子"""
    s = SentenceSplitter()
    assert s.add("你") == []
    assert s.add("好") == []
    assert s.add("，") == []
    assert s.add("我") == []
    assert s.add("是") == []
    assert s.add("李") == []
    assert s.add("白") == []
    result = s.add("。")
    assert result == ["你好，我是李白。"]
    assert s.flush() is None


def test_multiple_sentences_in_one_chunk():
    """一个 chunk 包含多个句子"""
    s = SentenceSplitter()
    result = s.add("你好。我是李白。")
    assert result == ["你好。", "我是李白。"]
    assert s.flush() is None


def test_mixed_chunks_and_sentences():
    """混合场景：多个 chunk 后出现多句"""
    s = SentenceSplitter()
    assert s.add("第一句") == []
    result = s.add("完成。第二句也完成！")
    assert result == ["第一句完成。", "第二句也完成！"]
    assert s.flush() is None


def test_all_endings():
    """所有句末标点都能触发切分"""
    for ending in "。！？…；":
        s = SentenceSplitter()
        result = s.add(f"内容{ending}")
        assert result == [f"内容{ending}"], f"Failed for ending: {ending}"


def test_newline_as_ending():
    """换行符也触发切分"""
    s = SentenceSplitter()
    result = s.add("第一行\n第二行\n")
    assert result == ["第一行\n", "第二行\n"]


def test_flush_remaining():
    """flush 返回 buffer 中剩余文本"""
    s = SentenceSplitter()
    s.add("你好。剩余部分")
    assert s.flush() == "剩余部分"
    assert s.flush() is None


def test_flush_empty():
    """buffer 为空时 flush 返回 None"""
    s = SentenceSplitter()
    assert s.flush() is None


def test_empty_chunk():
    """空 chunk 不影响 buffer"""
    s = SentenceSplitter()
    assert s.add("") == []
    assert s.flush() is None


def test_strip_sentences():
    """切分结果 strip 后为空则不返回"""
    s = SentenceSplitter()
    result = s.add("。")
    assert result == ["。"]


def test_reuse_after_flush():
    """flush 后可以继续使用"""
    s = SentenceSplitter()
    s.add("第一句。")
    s.flush()
    assert s.add("第二句。") == ["第二句。"]
    assert s.flush() is None
