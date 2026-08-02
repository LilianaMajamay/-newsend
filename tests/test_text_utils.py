"""文本处理工具测试"""

from src.utils.text_utils import clean_text, extract_news_title, format_news_content


def test_extract_news_title():
    content = "央行宣布降准。市场反应积极。"
    assert extract_news_title(content) == "央行宣布降准"


def test_extract_news_title_truncate():
    content = "很长的标题" * 20
    title = extract_news_title(content, max_length=30)
    assert len(title) <= 33  # 30 + "..."
    assert title.endswith("...")


def test_format_news_content_trim():
    content = "  央行宣布降准。  "
    assert format_news_content(content) == "央行宣布降准。"


def test_format_news_content_truncate():
    content = "字" * 500
    assert len(format_news_content(content, max_length=300)) <= 303


def test_clean_text_removes_html():
    text = "<p>央行<b>降准</b></p>"
    assert clean_text(text) == "央行降准"
