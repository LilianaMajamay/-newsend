"""
定时推送工作进程
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from multiprocessing import Queue

from config import SCHEDULED_PUSH_THRESHOLD
from src.core import CacheManager
from src.database import DatabaseManager
from src.pushers import PushManager
from src.utils.logger import log

from .base_worker import BaseWorker


class ScheduledPushWorker(BaseWorker):
    """定时推送工作进程"""
    
    def __init__(self, name: str, analyzed_news_queue: Queue | None = None):
        super().__init__(name)
        self.analyzed_news_queue = analyzed_news_queue
        self.cache_manager = None
        self.push_manager = None
        self.db_manager = None
        self.news_buffer = []  # 新闻缓冲区
    
    def work_loop(self):
        """工作循环"""
        log("⏰ 启动定时推送进程")
        
        # 初始化组件
        self.cache_manager = CacheManager()
        self.push_manager = PushManager(self.cache_manager)
        self.db_manager = DatabaseManager()
        
        last_push_time = 0
        
        while not self.stop_event.is_set():
            try:
                current_time = datetime.now()
                current_minute = current_time.minute
                current_second = current_time.second
                
                # 收集AI分析完成的新闻
                self._collect_analyzed_news()
                
                # 检查是否到了推送时间（每5分钟推送一次）
                push_minutes = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55]
                
                if (current_minute in push_minutes and 
                    current_second <= 30 and 
                    time.time() - last_push_time > 240):  # 至少间隔4分钟
                    
                    # 计算时间范围
                    end_time = current_time.replace(second=0, microsecond=0)
                    start_time = end_time - timedelta(minutes=5)
                    time_range = f"{start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}"
                    
                    log(f"⏰ 开始定时推送: {time_range}")
                    
                    # 从数据库获取该时间段的新闻
                    news_list = self._get_news_in_timerange(start_time, end_time)
                    
                    # 合并缓冲区中的AI分析结果
                    merged_news = self._merge_ai_analysis(news_list)
                    
                    # 执行推送
                    if merged_news:
                        success = self.push_manager.send_scheduled_notification(merged_news, time_range)
                        if success:
                            log(f"✅ 定时推送成功: {time_range}, {len(merged_news)}条新闻")
                        else:
                            log(f"❌ 定时推送失败: {time_range}")
                    else:
                        log(f"📰 时段 {time_range} 无重要新闻，跳过推送")
                    
                    # 清空缓冲区
                    self.news_buffer.clear()
                    last_push_time = time.time()
                    
                    # 等待一段时间避免重复推送
                    self.sleep_with_check(60)
                else:
                    self.sleep_with_check(10)  # 非推送时间，每10秒检查一次
                    
            except Exception as e:
                log(f"❌ 定时推送进程异常: {e}")
                self.sleep_with_check(5)
    
    def _collect_analyzed_news(self):
        """收集AI分析完成的新闻"""
        if not self.analyzed_news_queue:
            return
        
        try:
            while not self.analyzed_news_queue.empty():
                analyzed_news = self.analyzed_news_queue.get_nowait()
                self.news_buffer.append(analyzed_news)
                log(f"📊 收集到AI分析结果: {analyzed_news.get('title', '未知标题')[:30]}...")
        except Exception:
            pass
    
    def _get_news_in_timerange(self, start_time: datetime, end_time: datetime):
        """获取指定时间范围内的新闻"""
        try:
            return self.db_manager.get_news_in_timerange(start_time, end_time)
        except Exception as e:
            log(f"❌ 获取时间范围新闻失败: {e}")
            return []
    
    def _merge_ai_analysis(self, news_list):
        """合并AI分析结果"""
        # 创建AI分析结果的映射
        ai_analysis_map = {}
        for news in self.news_buffer:
            news_id = news.get('id', '')
            if news_id:
                ai_analysis_map[news_id] = news.get('ai_analysis', '')
        
        # 合并分析结果到新闻列表
        merged_news = []
        for news in news_list:
            news_id = news.get('id', '')
            # 数据库里已有 AI 结果则优先使用，否则用缓冲区中在途的分析结果补充
            if news_id in ai_analysis_map and not news.get('ai_analysis'):
                news['ai_analysis'] = ai_analysis_map[news_id]
            
            # 只推送重要新闻
            if news.get('importance', 1) >= SCHEDULED_PUSH_THRESHOLD:
                merged_news.append(news)
        
        return merged_news
