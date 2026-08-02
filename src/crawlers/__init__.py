"""
新闻爬取模块
"""

from .base_crawler import BaseCrawler
from .news_crawler import NewsCrawler

__all__ = ['BaseCrawler', 'NewsCrawler']