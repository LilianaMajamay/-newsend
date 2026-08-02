"""
缓存管理模块
"""

import time
from typing import Dict, Tuple, Any, Optional
from src.utils.logger import log


class CacheManager:
    """缓存管理器"""
    
    def __init__(self):
        self.pushed_news_cache: Dict[str, float] = {}  # 已推送新闻缓存 {news_id: push_time}
        self.pushed_batch_cache: Dict[str, float] = {}  # 已推送批次缓存 {time_range: push_time}
        self.ai_analysis_cache: Dict[str, Tuple[str, float]] = {}  # AI分析结果缓存 {content_hash: (analysis_result, cache_time)}
        self.last_instant_push_time: float = 0  # 上次即时推送的时间戳
    
    def is_news_pushed(self, news_id: str, expire_time: int = 3600) -> bool:
        """检查新闻是否已推送"""
        if news_id not in self.pushed_news_cache:
            return False
        
        current_time = time.time()
        push_time = self.pushed_news_cache[news_id]
        
        # 检查是否过期
        if current_time - push_time > expire_time:
            del self.pushed_news_cache[news_id]
            return False
        
        return True
    
    def mark_news_pushed(self, news_id: str):
        """标记新闻已推送"""
        self.pushed_news_cache[news_id] = time.time()
    
    def is_batch_pushed(self, time_range: str, expire_time: int = 3600) -> bool:
        """检查批次是否已推送"""
        if time_range not in self.pushed_batch_cache:
            return False
        
        current_time = time.time()
        push_time = self.pushed_batch_cache[time_range]
        
        # 检查是否过期
        if current_time - push_time > expire_time:
            del self.pushed_batch_cache[time_range]
            return False
        
        return True
    
    def mark_batch_pushed(self, time_range: str):
        """标记批次已推送"""
        self.pushed_batch_cache[time_range] = time.time()
    
    def get_ai_analysis(self, content_hash: str, expire_time: int = 7200) -> Optional[str]:
        """获取AI分析缓存"""
        if content_hash not in self.ai_analysis_cache:
            return None
        
        analysis_result, cache_time = self.ai_analysis_cache[content_hash]
        current_time = time.time()
        
        # 检查是否过期
        if current_time - cache_time > expire_time:
            del self.ai_analysis_cache[content_hash]
            return None
        
        return analysis_result
    
    def set_ai_analysis(self, content_hash: str, analysis_result: str):
        """设置AI分析缓存"""
        self.ai_analysis_cache[content_hash] = (analysis_result, time.time())
    
    def can_instant_push(self, cooldown: int = 30) -> bool:
        """检查是否可以进行即时推送"""
        current_time = time.time()
        return current_time - self.last_instant_push_time >= cooldown
    
    def mark_instant_push(self):
        """标记已进行即时推送"""
        self.last_instant_push_time = time.time()
    
    def cleanup_expired_cache(self, news_expire: int = 3600, ai_expire: int = 7200):
        """清理过期缓存"""
        current_time = time.time()
        
        # 清理过期的新闻推送缓存
        expired_news = [
            news_id for news_id, push_time in self.pushed_news_cache.items()
            if current_time - push_time > news_expire
        ]
        for news_id in expired_news:
            del self.pushed_news_cache[news_id]
        
        # 清理过期的批次推送缓存
        expired_batches = [
            time_range for time_range, push_time in self.pushed_batch_cache.items()
            if current_time - push_time > news_expire
        ]
        for time_range in expired_batches:
            del self.pushed_batch_cache[time_range]
        
        # 清理过期的AI分析缓存
        expired_ai = [
            content_hash for content_hash, (_, cache_time) in self.ai_analysis_cache.items()
            if current_time - cache_time > ai_expire
        ]
        for content_hash in expired_ai:
            del self.ai_analysis_cache[content_hash]
        
        if expired_news or expired_batches or expired_ai:
            log(f"🧹 清理过期缓存: 新闻{len(expired_news)}条, 批次{len(expired_batches)}个, AI分析{len(expired_ai)}条")
    
    def get_cache_stats(self) -> Dict[str, int]:
        """获取缓存统计信息"""
        return {
            'pushed_news': len(self.pushed_news_cache),
            'pushed_batches': len(self.pushed_batch_cache),
            'ai_analysis': len(self.ai_analysis_cache)
        }
