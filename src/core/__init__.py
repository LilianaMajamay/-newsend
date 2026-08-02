"""
核心功能模块
"""

from .news_classifier import classify_news, evaluate_news_importance
from .cache_manager import CacheManager

__all__ = ['classify_news', 'evaluate_news_importance', 'CacheManager']