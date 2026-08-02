"""
新闻处理工作进程
"""

from __future__ import annotations

import time
from multiprocessing import Queue

from config import ENABLE_FAST_PUSH, INSTANT_PUSH_THRESHOLD
from src.analyzers import AIAnalyzer, LocalAnalyzer
from src.core import CacheManager, classify_news, evaluate_news_importance
from src.database import DatabaseManager
from src.pushers import PushManager
from src.utils.logger import log

from .base_worker import BaseWorker


class NewsProcessorWorker(BaseWorker):
    """新闻处理工作进程"""
    
    def __init__(self, name: str, news_queue: Queue, ai_queue: Queue | None = None):
        super().__init__(name)
        self.news_queue = news_queue
        self.ai_queue = ai_queue
        self.cache_manager = None
        self.ai_analyzer = None
        self.local_analyzer = None
        self.push_manager = None
        self.db_manager = None
    
    def work_loop(self):
        """工作循环"""
        log("📝 启动新闻处理进程")
        
        # 初始化组件
        self.cache_manager = CacheManager()
        self.ai_analyzer = AIAnalyzer(self.cache_manager)
        self.local_analyzer = LocalAnalyzer()
        self.push_manager = PushManager(self.cache_manager)
        self.db_manager = DatabaseManager()

        last_cleanup_time = time.time()
        CACHE_CLEANUP_INTERVAL = 600  # 每10分钟清理一次过期缓存，控制内存增长
        
        while not self.stop_event.is_set():
            try:
                current_time = time.time()

                # 定期清理过期缓存
                if current_time - last_cleanup_time > CACHE_CLEANUP_INTERVAL:
                    self.cache_manager.cleanup_expired_cache()
                    last_cleanup_time = current_time

                # 从队列获取新闻
                try:
                    news_type, news_data = self.news_queue.get(timeout=1)

                    # 跨进程去重：数据库已存在（24小时内）的新闻直接跳过
                    news_id = news_data.get('id', '')
                    if news_id and self.db_manager.is_news_exists(news_id):
                        log(f"🔄 新闻已处理过，跳过: {news_id}")
                        continue
                    
                    # 对新闻进行分类和重要性评估
                    category = classify_news(news_data['content'])
                    importance = evaluate_news_importance(news_data['content'], category)
                    
                    processed_news = {
                        'id': news_id,
                        'content': news_data['content'],
                        'time': news_data['time'],
                        'title': news_data.get('title', ''),
                        'source': news_data.get('source', ''),
                        'url': news_data.get('url', ''),
                        'category': category,
                        'importance': importance,
                        'type': news_type
                    }
                    
                    if news_type == "instant":
                        self._process_instant_news(processed_news)
                    elif news_type == "scheduled":
                        self._process_scheduled_news(processed_news)
                        
                except Exception as e:
                    if "Empty" not in str(e):  # 忽略队列为空的异常
                        log(f"❌ 新闻处理异常: {e}")
                    self.sleep_with_check(0.1)
                    
            except Exception as e:
                log(f"❌ 新闻处理进程异常: {e}")
                self.sleep_with_check(1)
    
    def _process_instant_news(self, processed_news):
        """处理即时新闻"""
        try:
            importance = processed_news['importance']
            
            # 即时推送：4星及以上新闻进行AI分析后一起推送
            if importance >= INSTANT_PUSH_THRESHOLD:
                if ENABLE_FAST_PUSH:
                    # 快速推送：本地快速分析后立即推送，不等待 AI
                    log(f"🚨 发现{importance}星重要新闻，快速推送（本地分析）...")
                    local_analysis = self.local_analyzer.analyze_news_impact_local(
                        processed_news['content'],
                        {'industry_boards': [], 'concept_boards': []}
                    )
                    analyzed_news = {**processed_news, 'ai_analysis': local_analysis}
                else:
                    log(f"🚨 发现{importance}星重要新闻，开始AI分析...")
                    # 带超时的AI分析
                    analyzed_news = self.ai_analyzer.analyze_single_news_with_timeout(processed_news)
                
                # 推送包含AI分析的完整新闻；推送成功才入库，
                # 失败时保持未入库状态，下一轮爬取可自动重试
                success = self.push_manager.send_instant_notification_with_ai(analyzed_news)
                if success:
                    self.db_manager.save_news(analyzed_news)
                else:
                    log("⚠️ 即时推送未成功，暂不入库，等待下轮爬取重试")
            else:
                log(f"📰 即时新闻{importance}星，重要性不足，跳过推送")
                # 仍然保存到数据库
                self.db_manager.save_news(processed_news)
                
        except Exception as e:
            log(f"❌ 处理即时新闻失败: {e}")
    
    def _process_scheduled_news(self, processed_news):
        """处理定时新闻"""
        try:
            importance = processed_news['importance']
            
            # 定时新闻先保存到数据库
            self.db_manager.save_news(processed_news)
            
            # 如果有AI分析队列，将新闻放入队列进行批量分析
            if self.ai_queue and importance >= 2:  # 2星及以上进行AI分析
                self.ai_queue.put(processed_news)
                log(f"📊 定时新闻已加入AI分析队列: {importance}星 [{processed_news['category']}]")
            else:
                log(f"📊 定时新闻已处理: {importance}星 [{processed_news['category']}]")
                
        except Exception as e:
            log(f"❌ 处理定时新闻失败: {e}")
