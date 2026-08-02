"""新闻分类与重要性评估测试"""

from src.core.news_classifier import classify_news, evaluate_news_importance


def test_classify_economic_news():
    content = "央行宣布降准0.5个百分点，释放流动性约1万亿元，股市大涨，银行板块领涨"
    assert classify_news(content) == "经济新闻"


def test_classify_political_news():
    content = "国务院召开常务会议，研究部署进一步落实稳外贸政策"
    assert classify_news(content) == "政治新闻"


def test_classify_unknown_news():
    assert classify_news("今天天气很好，适合外出散步") == "其他新闻"


def test_importance_high_for_major_economic_news():
    content = "央行宣布降准0.5个百分点，释放流动性约1万亿元，股市大涨，银行板块领涨"
    category = classify_news(content)
    importance = evaluate_news_importance(content, category)
    assert 4 <= importance <= 5


def test_importance_low_for_trivial_news():
    content = "天气不错，适合散步"
    category = classify_news(content)
    importance = evaluate_news_importance(content, category)
    assert importance == 1


def test_importance_always_in_valid_range():
    samples = [
        "某地举办文化展览活动",
        "突发！某地发生地震，救援工作正在进行",
        "上市公司发布业绩预告，净利润同比增长50%",
    ]
    for content in samples:
        category = classify_news(content)
        importance = evaluate_news_importance(content, category)
        assert 1 <= importance <= 5
