"""缓存管理器测试"""

import time

from src.core.cache_manager import CacheManager


def test_news_pushed_cache():
    cache = CacheManager()
    assert not cache.is_news_pushed("news_1")
    cache.mark_news_pushed("news_1")
    assert cache.is_news_pushed("news_1")
    assert not cache.is_news_pushed("news_2")


def test_news_pushed_cache_expire():
    cache = CacheManager()
    cache.mark_news_pushed("news_1")
    # 过期后应返回 False 并清理
    assert not cache.is_news_pushed("news_1", expire_time=-1)
    assert "news_1" not in cache.pushed_news_cache


def test_batch_pushed_cache():
    cache = CacheManager()
    assert not cache.is_batch_pushed("10:00-10:05")
    cache.mark_batch_pushed("10:00-10:05")
    assert cache.is_batch_pushed("10:00-10:05")


def test_ai_analysis_cache():
    cache = CacheManager()
    content_hash = "abc123"
    assert cache.get_ai_analysis(content_hash) is None
    cache.set_ai_analysis(content_hash, "市场影响: 利好")
    assert cache.get_ai_analysis(content_hash) == "市场影响: 利好"
    assert cache.get_ai_analysis(content_hash, expire_time=-1) is None


def test_instant_push_cooldown():
    cache = CacheManager()
    assert cache.can_instant_push(cooldown=30)
    cache.mark_instant_push()
    assert not cache.can_instant_push(cooldown=30)
    assert cache.can_instant_push(cooldown=0)


def test_cleanup_expired_cache():
    cache = CacheManager()
    cache.mark_news_pushed("news_old")
    cache.mark_batch_pushed("10:00-10:05")
    cache.set_ai_analysis("hash_old", "分析结果")
    # 用一个负过期时间强制清理所有缓存
    cache.cleanup_expired_cache(news_expire=-1, ai_expire=-1)
    assert cache.get_cache_stats() == {"pushed_news": 0, "pushed_batches": 0, "ai_analysis": 0}
