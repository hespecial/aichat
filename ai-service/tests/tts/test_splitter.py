from app.tts.splitter import SentenceSplitter


def test_single_sentence_ending():
    """单个句号结尾的句子"""
    s = SentenceSplitter()
    result = s.add("你好。")
    assert result == []  # 不足15个中文字，不分句
    assert s.flush() == "你好。"


def test_no_ending():
    """没有句末标点，累积在 buffer 中"""
    s = SentenceSplitter()
    result = s.add("你好")
    assert result == []
    result = s.add("世界")
    assert result == []
    assert s.flush() == "你好世界"


def test_multiple_chunks_one_sentence():
    """多个 chunk 组成一个长句子（≥15中文字才分句）"""
    s = SentenceSplitter()
    # "你好，我是李白。" = 7个中文字 → 不分句
    for ch in "你好，我是李白。":
        s.add(ch)
    assert s.flush() == "你好，我是李白。"

    s2 = SentenceSplitter()
    # "你好我是一段很长很长很长的文字对吧。" = 17个中文字 → 分句
    for ch in "你好我是一段很长很长很长的文字对吧。":
        s2.add(ch)
    assert s2.add("") == []
    # 需要一次性add或累积到15字+标点
    s3 = SentenceSplitter()
    result = s3.add("你好我是一段很长很长很长的文字对吧。")
    assert result == ["你好我是一段很长很长很长的文字对吧。"]
    assert s3.flush() is None


def test_multiple_sentences_in_one_chunk():
    """短句（<15字）合并后再切分"""
    s = SentenceSplitter()
    result = s.add("这是一段很长很长的第一句话。这是第二段也很长很长的话！")
    # 第一句13字 + 第二句12字 = 25字 ≥ 15，合并为一条输出
    assert result == ["这是一段很长很长的第一句话。这是第二段也很长很长的话！"]
    assert s.flush() is None

    # 两句各自≥15字，分别切分
    s2 = SentenceSplitter()
    result2 = s2.add("这是一段非常非常非常长的第一句话。这也是一段非常非常非常长的第二句话！")
    assert result2 == ["这是一段非常非常非常长的第一句话。", "这也是一段非常非常非常长的第二句话！"]
    assert s2.flush() is None


def test_mixed_chunks_and_sentences():
    """混合场景：短句累积，长句切分"""
    s = SentenceSplitter()
    # "第一句完成。" = 5字 → 不分句
    assert s.add("第一句") == []
    result = s.add("完成。第二句也很长很长很长了！")
    # "第一句完成。第二句也很长很长很长了！" = 19字 → 整体分句
    assert result == ["第一句完成。第二句也很长很长很长了！"]
    assert s.flush() is None


def test_all_endings():
    """所有句末标点都能触发切分（需≥15中文字）"""
    for ending in "。！？…；":
        s = SentenceSplitter()
        long_text = f"这是一段很长很长很长的测试内容{ending}"
        result = s.add(long_text)
        assert result == [long_text], f"Failed for ending: {ending}"


def test_newline_as_ending():
    """换行符也触发切分（需≥15中文字，短行会合并）"""
    s = SentenceSplitter()
    result = s.add("这是一段很长很长的第一行\n这是第二行也很长很长\n")
    # 两行各 <15 字，合并为一条
    assert result == ["这是一段很长很长的第一行\n这是第二行也很长很长\n"]


def test_short_sentence_not_split():
    """短句（<15中文字）遇到标点也不分句"""
    s = SentenceSplitter()
    result = s.add("好的。")
    assert result == []
    assert s.flush() == "好的。"


def test_short_then_long_accumulates():
    """短句累积到≥15字后再分句"""
    s = SentenceSplitter()
    s.add("你好。")
    s.add("世界。")
    # "你好。世界。" = 4字，仍然不够
    assert s.flush() == "你好。世界。"

    s2 = SentenceSplitter()
    s2.add("这是一句很长很长的话。")
    # 12字，不够
    assert s2.flush() == "这是一句很长很长的话。"

    s3 = SentenceSplitter()
    s3.add("这是一段非常非常非常长的测试句子对吧。")
    # 18字，够了
    assert s3.flush() is None
    result = s3.add("这是一段非常非常非常长的测试句子对吧。")
    assert result == ["这是一段非常非常非常长的测试句子对吧。"]


def test_flush_remaining():
    """flush 返回 buffer 中剩余文本"""
    s = SentenceSplitter()
    s.add("这是一段很长的话。剩余部分")
    assert s.flush() == "这是一段很长的话。剩余部分"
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


def test_reuse_after_flush():
    """flush 后可以继续使用"""
    s = SentenceSplitter()
    s.add("这是一段非常非常非常长的句子。")
    s.flush()
    assert s.add("这是一段非常非常非常长的第二句。") == ["这是一段非常非常非常长的第二句。"]
    assert s.flush() is None
