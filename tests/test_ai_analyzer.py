"""AI 分析器测试（mock 网络请求，不真实调用 DeepSeek）"""

from src.analyzers.ai_analyzer import AIAnalyzer
from src.core.cache_manager import CacheManager


class FakeResponse:
    def __init__(self, content):
        self._content = content

    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


def test_analyze_news_impact_with_mock(monkeypatch):
    analyzer = AIAnalyzer(CacheManager())

    def fake_post(url, json=None, headers=None, timeout=None):
        return FakeResponse("市场影响: 利好\n相关板块: 银行")

    monkeypatch.setattr("src.analyzers.ai_analyzer.requests.post", fake_post)
    result = analyzer.analyze_news_impact("央行降准", {"industry_boards": ["银行"], "concept_boards": []})
    assert "利好" in result


def test_fallback_to_local_when_request_fails(monkeypatch):
    analyzer = AIAnalyzer(CacheManager())

    def fake_post(url, json=None, headers=None, timeout=None):
        raise ConnectionError("network down")

    monkeypatch.setattr("src.analyzers.ai_analyzer.requests.post", fake_post)
    result = analyzer.analyze_news_impact("央行降准，市场大涨", {"industry_boards": [], "concept_boards": []})
    assert "市场影响" in result


def test_fallback_disabled_when_flag_off(monkeypatch):
    monkeypatch.setattr("src.analyzers.ai_analyzer.ENABLE_LOCAL_ANALYSIS", False)
    analyzer = AIAnalyzer(CacheManager())

    def fake_post(url, json=None, headers=None, timeout=None):
        raise ConnectionError("network down")

    monkeypatch.setattr("src.analyzers.ai_analyzer.requests.post", fake_post)
    result = analyzer.analyze_news_impact("央行降准", {"industry_boards": [], "concept_boards": []})
    assert result.startswith("AI分析失败")


def test_ai_cache_used(monkeypatch):
    analyzer = AIAnalyzer(CacheManager())
    call_count = {"n": 0}

    def fake_call(prompt):
        call_count["n"] += 1
        return "市场影响: 中性"

    monkeypatch.setattr(analyzer, "_call_deepseek", fake_call)
    news = {"id": "n1", "content": "央行降准", "time": "2026-08-02 10:00:00"}
    first = analyzer.analyze_single_news(news)
    second = analyzer.analyze_single_news(news)
    assert first["ai_analysis"] == second["ai_analysis"] == "市场影响: 中性"
    assert call_count["n"] == 1  # 第二次命中缓存


def test_ai_cache_disabled(monkeypatch):
    monkeypatch.setattr("src.analyzers.ai_analyzer.ENABLE_AI_CACHE", False)
    analyzer = AIAnalyzer(CacheManager())
    call_count = {"n": 0}

    def fake_call(prompt):
        call_count["n"] += 1
        return "市场影响: 中性"

    monkeypatch.setattr(analyzer, "_call_deepseek", fake_call)
    news = {"id": "n1", "content": "央行降准", "time": "2026-08-02 10:00:00"}
    analyzer.analyze_single_news(news)
    analyzer.analyze_single_news(news)
    assert call_count["n"] == 2  # 关闭缓存后每次都调用


def test_model_uses_deepseek_v4_flash():
    from config import AI_MODEL
    assert AI_MODEL == "deepseek-v4-flash"
