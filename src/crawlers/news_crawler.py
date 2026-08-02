"""
新闻爬虫实现
"""

import json
import re
import time
from datetime import datetime, timedelta
from typing import Any

from src.utils.logger import log

from .base_crawler import BaseCrawler


class NewsCrawler(BaseCrawler):
    """新闻爬虫"""
    
    def __init__(self):
        super().__init__()
        self.base_urls = {
            'sina_7x24': 'https://finance.sina.com.cn/7x24/',
        }
    
    def crawl_recent_news(self, minutes: int = 5) -> list[dict[str, Any]]:
        """爬取最近的新闻"""
        all_news = []
        
        # 优先爬取新浪财经7x24新闻
        sina_7x24_news = self._crawl_sina_7x24_news(minutes)
        all_news.extend(sina_7x24_news)

        # 去重和排序
        unique_news = self._deduplicate_news(all_news)
        
        return unique_news
    
    def crawl_recent_news_for_instant(self) -> list[dict[str, Any]]:
        """爬取用于即时推送的最新新闻（最近30秒）"""
        return self.crawl_recent_news(minutes=1)  # 1分钟内的新闻
    
    def crawl_recent_news_for_scheduled(self) -> list[dict[str, Any]]:
        """爬取用于定时推送的新闻（最近5分钟）"""
        return self.crawl_recent_news(minutes=5)
    
    def _crawl_sina_7x24_news(self, minutes: int) -> list[dict[str, Any]]:
        """爬取新浪财经7x24小时新闻"""
        news_list = []
        
        # 处理新闻数据
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(minutes=minutes)
        
        try:
            # 直接使用新浪财经滚动新闻API，这个更稳定
            api_url = 'https://feed.mix.sina.com.cn/api/roll/get'
            params = {
                'pageid': 153,  # 财经频道
                'lid': 2509,    # 7x24新闻
                'k': '',
                'num': 50,
                'page': 1,
                'r': int(time.time())
            }
            
            response = self.get_page(api_url, params=params)
            if not response:
                log("⚠️ 新浪财经API请求失败，尝试备用方法")
                return self._crawl_sina_7x24_backup(minutes)
            
            data = response.json()
            
            if 'result' not in data or 'data' not in data['result']:
                log("⚠️ 新浪财经API响应格式异常，尝试备用方法")
                return self._crawl_sina_7x24_backup(minutes)
            
            # 处理新闻数据
            for item in data['result']['data']:
                try:
                    if not isinstance(item, dict):
                        continue
                    
                    # 解析时间
                    news_time_str = item.get('ctime', '')
                    if not news_time_str:
                        continue
                    
                    # 处理时间戳格式
                    if news_time_str.isdigit():
                        news_time = datetime.fromtimestamp(int(news_time_str))
                        news_time_str = news_time.strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        try:
                            news_time = datetime.strptime(news_time_str, '%Y-%m-%d %H:%M:%S')
                        except Exception:
                            continue
                    
                    # 只要最近指定时间内的新闻
                    if news_time < cutoff_time:
                        continue
                    
                    # 提取新闻内容
                    title = item.get('title', '')
                    intro = item.get('intro', '')
                    content = f"{title} {intro}".strip()
                    
                    if not content:
                        continue
                    
                    # 构建新闻数据
                    news_data = {
                        'id': f"sina_7x24_{item.get('id', '')}",
                        'title': title,
                        'content': content,
                        'time': news_time_str,
                        'source': '新浪财经7x24',
                        'url': item.get('url', ''),
                        'timestamp': news_time.timestamp()
                    }
                    
                    if news_data['content'].strip():
                        news_list.append(news_data)
                        
                except Exception:
                    continue
            
            log(f"✅ 新浪财经7x24爬取成功: {len(news_list)} 条新闻")
            
        except Exception as e:
            log(f"❌ 爬取新浪财经7x24新闻失败: {e}")
            # 尝试备用方法
            return self._crawl_sina_7x24_backup(minutes)
        
        return news_list
    
    def _process_sina_7x24_data(self, data: dict, cutoff_time: datetime, news_list: list) -> bool:
        """处理新浪7x24数据"""
        try:
            # 尝试不同的数据结构
            data_paths = [
                ['result', 'data'],
                ['data'],
                ['items'],
                ['list']
            ]
            
            items = None
            for path in data_paths:
                temp_data = data
                try:
                    for key in path:
                        temp_data = temp_data[key]
                    if isinstance(temp_data, list):
                        items = temp_data
                        break
                except (KeyError, TypeError):
                    continue
            
            if not items:
                log("⚠️ 未找到有效的新闻数据")
                return False
            
            processed_count = 0
            for item in items:
                try:
                    if not isinstance(item, dict):
                        continue
                    
                    # 尝试不同的时间字段
                    create_time = (item.get('create_time') or 
                                 item.get('time') or 
                                 item.get('ctime') or 
                                 item.get('publish_time'))
                    
                    if not create_time:
                        continue
                    
                    # 处理时间格式
                    if isinstance(create_time, str) and create_time.isdigit():
                        create_time = int(create_time)
                    elif isinstance(create_time, str):
                        try:
                            news_time = datetime.strptime(create_time, '%Y-%m-%d %H:%M:%S')
                        except Exception:
                            continue
                    else:
                        news_time = datetime.fromtimestamp(int(create_time))
                    
                    if isinstance(create_time, int):
                        news_time = datetime.fromtimestamp(create_time)
                    
                    # 只要最近指定时间内的新闻
                    if news_time < cutoff_time:
                        continue
                    
                    # 提取新闻内容
                    content = (item.get('rich_text') or 
                             item.get('content') or 
                             item.get('text') or 
                             item.get('title') or '')
                    
                    if not content:
                        continue
                    
                    title = self._extract_title_from_content(content)
                    
                    # 构建新闻数据
                    news_data = {
                        'id': f"sina_7x24_{item.get('id', processed_count)}",
                        'title': title,
                        'content': content,
                        'time': news_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'source': '新浪财经7x24',
                        'url': f"https://finance.sina.com.cn/7x24/#{item.get('id', '')}",
                        'timestamp': news_time.timestamp()
                    }
                    
                    if news_data['content'].strip():
                        news_list.append(news_data)
                        processed_count += 1
                        
                except Exception:
                    continue
            
            log(f"✅ 新浪财经7x24数据处理成功: {processed_count} 条新闻")
            return processed_count > 0
            
        except Exception as e:
            log(f"❌ 处理新浪7x24数据失败: {e}")
            return False
    
    def _crawl_sina_7x24_backup(self, minutes: int) -> list[dict[str, Any]]:
        """新浪财经7x24备用爬取方法（解析HTML页面）"""
        news_list = []
        
        try:
            # 直接访问7x24页面
            response = self.get_page(self.base_urls['sina_7x24'])
            if not response:
                return news_list
            
            html_content = response.text
            
            # 使用正则表达式提取新闻数据
            # 查找页面中的新闻数据JSON
            json_pattern = r'window\.feedData\s*=\s*(\{.*?\});'
            json_match = re.search(json_pattern, html_content, re.DOTALL)
            
            if json_match:
                try:
                    feed_data = json.loads(json_match.group(1))
                    
                    current_time = datetime.now()
                    cutoff_time = current_time - timedelta(minutes=minutes)
                    
                    # 处理feed数据
                    if 'data' in feed_data and isinstance(feed_data['data'], list):
                        for item in feed_data['data']:
                            try:
                                create_time = item.get('create_time', 0)
                                if not create_time:
                                    continue
                                
                                news_time = datetime.fromtimestamp(int(create_time))
                                
                                if news_time < cutoff_time:
                                    continue
                                
                                content = item.get('rich_text', '') or item.get('content', '')
                                title = self._extract_title_from_content(content)
                                
                                news_data = {
                                    'id': f"sina_7x24_backup_{item.get('id', '')}",
                                    'title': title,
                                    'content': content,
                                    'time': news_time.strftime('%Y-%m-%d %H:%M:%S'),
                                    'source': '新浪财经7x24',
                                    'url': f"https://finance.sina.com.cn/7x24/#{item.get('id', '')}",
                                    'timestamp': news_time.timestamp()
                                }
                                
                                if news_data['content'].strip():
                                    news_list.append(news_data)
                                    
                            except Exception:
                                continue
                    
                    log(f"✅ 新浪财经7x24备用方法爬取成功: {len(news_list)} 条新闻")
                    
                except json.JSONDecodeError:
                    log("❌ 解析新浪7x24页面JSON数据失败")
            else:
                log("❌ 未找到新浪7x24页面数据")
                
        except Exception as e:
            log(f"❌ 新浪财经7x24备用方法失败: {e}")
        
        return news_list
    
    def _extract_title_from_content(self, content: str) -> str:
        """从内容中提取标题"""
        if not content:
            return "无标题"
        
        # 清理HTML标签
        content = re.sub(r'<[^>]+>', '', content)
        
        # 提取第一句话作为标题
        sentences = re.split(r'[。！？\n]', content.strip())
        if sentences and sentences[0]:
            title = sentences[0].strip()
            # 限制标题长度
            if len(title) > 100:
                title = title[:100] + "..."
            return title
        
        # 如果没有句号，直接截取前面部分
        if len(content) > 100:
            return content[:100] + "..."
        
        return content.strip()
    
    def _deduplicate_news(self, news_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """去重新闻"""
        seen_titles = set()
        unique_news = []
        
        # 按时间戳排序（最新的在前）
        sorted_news = sorted(news_list, key=lambda x: x.get('timestamp', 0), reverse=True)
        
        for news in sorted_news:
            title = news.get('title', '').strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_news.append(news)
        
        return unique_news
    
    def test_connection(self) -> bool:
        """测试网络连接"""
        try:
            response = self.get_page('https://www.baidu.com', timeout=5)
            return response is not None
        except Exception:
            return False
