from app.tools.city_adcode import resolve_adcode


def test_exact_match():
    assert resolve_adcode("北京市") == "110000"


def test_match_without_suffix():
    assert resolve_adcode("北京") == "110000"


def test_full_name_match():
    assert resolve_adcode("石家庄市") == "130100"


def test_unknown_city():
    assert resolve_adcode("不存在的城市") is None


def test_empty_string():
    assert resolve_adcode("") is None
