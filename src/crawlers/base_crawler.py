"""
爬虫基类
"""

from abc import ABC, abstractmethod
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import CRAWL_RETRY_TIMES, CRAWL_TIMEOUT
from src.utils.logger import log


class BaseCrawler(ABC):
    """爬虫基类"""
    
    def __init__(self):
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """创建HTTP会话"""
        session = requests.Session()
        
        # 设置重试策略
        retry_strategy = Retry(
            total=CRAWL_RETRY_TIMES,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # 设置请求头
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        return session
    
    def get_page(
        self, url: str, params: dict | None = None, timeout: int | None = None
    ) -> requests.Response | None:
        """获取网页内容"""
        if timeout is None:
            timeout = CRAWL_TIMEOUT
        
        try:
            response = self.session.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            log(f"❌ 请求失败 {url}: {e}")
            return None
    
    def post_page(
        self,
        url: str,
        data: dict | None = None,
        json_data: dict | None = None,
        timeout: int | None = None,
    ) -> requests.Response | None:
        """POST请求"""
        if timeout is None:
            timeout = CRAWL_TIMEOUT
        
        try:
            response = self.session.post(url, data=data, json=json_data, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            log(f"❌ POST请求失败 {url}: {e}")
            return None
    
    @abstractmethod
    def crawl_recent_news(self, minutes: int = 5) -> list[dict[str, Any]]:
        """爬取最近的新闻，子类需要实现"""
    
    def close(self):
        """关闭会话"""
        if self.session:
            self.session.close()
