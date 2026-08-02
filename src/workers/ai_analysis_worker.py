"""
AI分析工作进程
"""

import queue
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from multiprocessing import Queue

from config import (
    AI_ANALYSIS_THREADS,
    AI_BATCH_SIZE,
    AI_BATCH_TIMEOUT,
    ENABLE_BATCH_ANALYSIS,
)
from src.analyzers import AIAnalyzer
from src.core import CacheManager
from src.database import DatabaseManager
from src.utils.logger import log

from .base_worker import BaseWorker


class AIAnalysisWorker(BaseWorker):
    """AI分析工作进程（主要用于定时推送的批量分析）"""
    
    def __init__(self, name: str, input_queue: Queue, output_queue: Queue):
        super().__init__(name)
        self.input_queue = input_queue
        self.output_queue = output_queue
        self.cache_manager = None
        self.ai_analyzer = None
        self.db_manager = None
    
    def work_loop(self):
        """工作循环"""
        log("🤖 启动AI分析进程（定时推送专用）")
        
        # 初始化组件
        self.cache_manager = CacheManager()
        self.ai_analyzer = AIAnalyzer(self.cache_manager)
        self.db_manager = DatabaseManager()
        
        # 批量处理缓冲区
        batch_buffer = []
        last_batch_time = time.time()
        BATCH_SIZE = AI_BATCH_SIZE
        BATCH_TIMEOUT = AI_BATCH_TIMEOUT
        
        while not self.stop_event.is_set():
            try:
                current_time = time.time()
                
                # 从队列获取待分析的新闻
                try:
                    news_data = self.input_queue.get(timeout=1)
                    if not ENABLE_BATCH_ANALYSIS:
                        # 非批量模式：逐条立即分析
                        log(f"🤖 开始单条AI分析: {self._extract_title(news_data.get('content', ''))[:30]}...")
                        analyzed_news = self.ai_analyzer.analyze_single_news(news_data)
                        self.output_queue.put(analyzed_news)
                        self.db_manager.save_news(analyzed_news)  # AI结果落库
                        continue
                    batch_buffer.append(news_data)
                    log(f"🤖 定时新闻加入分析缓冲区: {self._extract_title(news_data.get('content', ''))[:30]}... (缓冲区: {len(batch_buffer)})")
                except queue.Empty:
                    pass

                if not ENABLE_BATCH_ANALYSIS:
                    self.sleep_with_check(0.1)
                    continue
                
                # 检查是否需要处理批量
                should_process_batch = (
                    len(batch_buffer) >= BATCH_SIZE or  # 达到批量大小
                    (batch_buffer and current_time - last_batch_time > BATCH_TIMEOUT) or  # 超时
                    (batch_buffer and self.input_queue.empty() and current_time - last_batch_time > 5)  # 队列空且有等待
                )
                
                if should_process_batch and batch_buffer:
                    log(f"🚀 开始批量AI分析: {len(batch_buffer)} 条定时新闻")
                    start_time = time.time()
                    
                    # 并行处理批量新闻
                    with ThreadPoolExecutor(max_workers=AI_ANALYSIS_THREADS) as executor:
                        # future -> 原始新闻 映射，避免完成顺序与缓冲区下标错位
                        future_to_news = {
                            executor.submit(self.ai_analyzer.analyze_single_news, news): news
                            for news in batch_buffer
                        }
                        
                        for future in as_completed(future_to_news):
                            original_news = future_to_news[future]
                            try:
                                analyzed_news = future.result(timeout=25)  # 单个分析超时25秒
                            except Exception as e:
                                log(f"❌ 批量分析中单条新闻失败: {e}")
                                # 即使失败也保留原始新闻并标记失败，避免丢失
                                analyzed_news = {**original_news, 'ai_analysis': f'AI分析失败: {e!s}'}

                            # 将分析结果放入输出队列（用于定时推送），并落库
                            self.output_queue.put(analyzed_news)
                            self.db_manager.save_news(analyzed_news)
                    
                    analysis_time = time.time() - start_time
                    log(f"✅ 批量AI分析完成: {len(batch_buffer)} 条新闻，耗时 {analysis_time:.1f}秒")
                    
                    # 清空缓冲区
                    batch_buffer.clear()
                    last_batch_time = current_time
                
                else:
                    self.sleep_with_check(0.1)  # 队列为空时短暂休息
                    
            except Exception as e:
                log(f"❌ AI分析进程异常: {e}")
                self.sleep_with_check(1)
    
    def _extract_title(self, content: str) -> str:
        """提取新闻标题"""
        if not content:
            return "无标题"
        
        # 简单提取第一句话作为标题
        sentences = content.split('。')
        if sentences and sentences[0]:
            return sentences[0].strip()
        
        return content[:50] if len(content) > 50 else content
