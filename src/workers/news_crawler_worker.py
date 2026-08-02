"""
新闻爬取工作进程
"""

import datetime
from multiprocessing import Queue

from config import INSTANT_CRAWL_INTERVAL
from src.crawlers import NewsCrawler
from src.utils.logger import log

from .base_worker import BaseWorker


class NewsCrawlerWorker(BaseWorker):
    """新闻爬取工作进程"""
    
    def __init__(self, name: str, crawl_type: str, news_queue: Queue):
        super().__init__(name)
        self.crawl_type = crawl_type  # 'instant' 或 'scheduled'
        self.news_queue = news_queue
        self.crawler = None
    
    def work_loop(self):
        """工作循环"""
        log(f"🔄 启动新闻爬取进程: {self.crawl_type}")
        
        # 初始化爬虫
        self.crawler = NewsCrawler()
        
        while not self.stop_event.is_set():
            try:
                if self.crawl_type == "instant":
                    # 即时推送：按配置间隔爬取最新新闻
                    log(f"⚡ 即时爬取检查: {datetime.datetime.now().strftime('%H:%M:%S')}")
                    news_list = self.crawler.crawl_recent_news_for_instant()
                    if news_list:
                        for news in news_list:
                            self.news_queue.put(('instant', news))
                        log(f"📰 即时爬取成功: {len(news_list)} 条新闻")
                    
                    self.sleep_with_check(INSTANT_CRAWL_INTERVAL)
                    
                elif self.crawl_type == "scheduled":
                    # 定时推送：每5分钟爬取前5分钟的新闻
                    current_time = datetime.datetime.now()
                    current_minute = current_time.minute
                    current_second = current_time.second
                    
                    # 在每5分钟时间段结束后1-2分钟进行爬取
                    target_minutes = [1, 6, 11, 16, 21, 26, 31, 36, 41, 46, 51, 56]
                    
                    if current_minute in target_minutes and current_second <= 30:
                        log(f"⏰ 定时爬取开始: {current_time.strftime('%H:%M:%S')}")
                        news_list = self.crawler.crawl_recent_news_for_scheduled()
                        if news_list:
                            log(f"📊 定时爬取成功: 获取到 {len(news_list)} 条新闻")
                            for news in news_list:
                                self.news_queue.put(('scheduled', news))
                        else:
                            log("⚠️ 定时爬取未获取到新闻")
                        
                        # 等待一段时间避免重复爬取同一时段
                        self.sleep_with_check(60)  # 等待1分钟
                    else:
                        self.sleep_with_check(10)  # 非推送时间点，每10秒检查一次
                
            except Exception as e:
                log(f"❌ 新闻爬取进程 {self.crawl_type} 异常: {e}")
                self.sleep_with_check(5)
        
        # 清理资源
        if self.crawler:
            self.crawler.close()
