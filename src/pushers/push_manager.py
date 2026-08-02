"""
推送管理器
"""

import time
from typing import Dict, Any, List
from datetime import datetime

from .wxpusher_client import WxPusherClient
from src.core.cache_manager import CacheManager
from src.utils.text_utils import extract_news_title, format_news_content
from config import (
    CACHE_EXPIRE_TIME,
    INSTANT_PUSH_COOLDOWN,
    INSTANT_PUSH_THRESHOLD,
    SCHEDULED_PUSH_THRESHOLD,
)
from src.utils.logger import log


class PushManager:
    """推送管理器"""
    
    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
        self.wx_client = WxPusherClient()
    
    def send_instant_notification(self, news_data: Dict[str, Any]) -> bool:
        """发送即时推送通知"""
        try:
            # 检查推送冷却时间
            if not self.cache_manager.can_instant_push(INSTANT_PUSH_COOLDOWN):
                log(f"⏰ 即时推送冷却中，跳过推送")
                return False
            
            # 检查重要性阈值
            importance = news_data.get('importance', 1)
            if importance < INSTANT_PUSH_THRESHOLD:
                log(f"📰 新闻重要性{importance}星，低于即时推送阈值{INSTANT_PUSH_THRESHOLD}星")
                return False
            
            # 检查是否已推送
            news_id = news_data.get('id', '')
            if news_id and self.cache_manager.is_news_pushed(news_id, CACHE_EXPIRE_TIME):
                log(f"🔄 新闻已推送，跳过: {news_id}")
                return False
            
            # 构建推送内容
            title = extract_news_title(news_data['content'])
            content = self._format_instant_message(news_data)
            
            # 发送推送
            success = self.wx_client.send_message(content, f"🚨 {importance}星重要新闻: {title}")
            
            if success:
                # 标记已推送
                if news_id:
                    self.cache_manager.mark_news_pushed(news_id)
                self.cache_manager.mark_instant_push()
                log(f"✅ 即时推送成功: {title}")
                return True
            else:
                log(f"❌ 即时推送失败: {title}")
                return False
                
        except Exception as e:
            log(f"❌ 即时推送异常: {e}")
            return False
    
    def send_instant_notification_with_ai(self, analyzed_news: Dict[str, Any]) -> bool:
        """发送包含AI分析的即时推送"""
        try:
            # 检查推送冷却时间
            if not self.cache_manager.can_instant_push(INSTANT_PUSH_COOLDOWN):
                log(f"⏰ 即时推送冷却中，跳过推送")
                return False
            
            # 检查重要性阈值
            importance = analyzed_news.get('importance', 1)
            if importance < INSTANT_PUSH_THRESHOLD:
                log(f"📰 新闻重要性{importance}星，低于即时推送阈值{INSTANT_PUSH_THRESHOLD}星")
                return False
            
            # 检查是否已推送
            news_id = analyzed_news.get('id', '')
            if news_id and self.cache_manager.is_news_pushed(news_id, CACHE_EXPIRE_TIME):
                log(f"🔄 新闻已推送，跳过: {news_id}")
                return False
            
            # 构建推送内容
            title = extract_news_title(analyzed_news['content'])
            content = self._format_instant_message_with_ai(analyzed_news)
            
            # 发送推送
            success = self.wx_client.send_message(content, f"🚨 {importance}星重要新闻: {title}")
            
            if success:
                # 标记已推送
                if news_id:
                    self.cache_manager.mark_news_pushed(news_id)
                self.cache_manager.mark_instant_push()
                log(f"✅ 即时推送成功(含AI分析): {title}")
                return True
            else:
                log(f"❌ 即时推送失败: {title}")
                return False
                
        except Exception as e:
            log(f"❌ 即时推送异常: {e}")
            return False
    
    def send_scheduled_notification(self, news_list: List[Dict[str, Any]], time_range: str) -> bool:
        """发送定时推送通知"""
        try:
            # 检查是否已推送该时段
            if self.cache_manager.is_batch_pushed(time_range, CACHE_EXPIRE_TIME):
                log(f"🔄 时段 {time_range} 已推送，跳过")
                return False
            
            # 过滤重要新闻
            important_news = [
                news for news in news_list 
                if news.get('importance', 1) >= SCHEDULED_PUSH_THRESHOLD
            ]
            
            if not important_news:
                log(f"📰 时段 {time_range} 无重要新闻，跳过推送")
                # 仍然标记为已推送，避免重复检查
                self.cache_manager.mark_batch_pushed(time_range)
                return False
            
            # 构建推送内容
            content = self._format_scheduled_message(important_news, time_range)
            
            # 发送推送
            success = self.wx_client.send_message(
                content, 
                f"📊 定时新闻汇总 {time_range} ({len(important_news)}条)"
            )
            
            if success:
                # 标记已推送
                self.cache_manager.mark_batch_pushed(time_range)
                log(f"✅ 定时推送成功: {time_range}, {len(important_news)}条新闻")
                return True
            else:
                log(f"❌ 定时推送失败: {time_range}")
                return False
                
        except Exception as e:
            log(f"❌ 定时推送异常: {e}")
            return False
    
    def _format_instant_message(self, news_data: Dict[str, Any]) -> str:
        """格式化即时推送消息"""
        importance = news_data.get('importance', 1)
        category = news_data.get('category', '其他新闻')
        time_str = news_data.get('time', datetime.now().strftime('%H:%M:%S'))
        
        stars = '⭐' * importance
        content = format_news_content(news_data['content'])
        
        message = f"""🚨 即时重要新闻 {stars}

📂 分类: {category}
⏰ 时间: {time_str}

📰 内容:
{content}

---
⚡ 即时推送系统"""
        
        return message
    
    def _format_instant_message_with_ai(self, analyzed_news: Dict[str, Any]) -> str:
        """格式化包含AI分析的即时推送消息"""
        importance = analyzed_news.get('importance', 1)
        category = analyzed_news.get('category', '其他新闻')
        time_str = analyzed_news.get('time', datetime.now().strftime('%H:%M:%S'))
        ai_analysis = analyzed_news.get('ai_analysis', '暂无AI分析')
        
        stars = '⭐' * importance
        content = format_news_content(analyzed_news['content'])
        
        message = f"""🚨 即时重要新闻 {stars}

📂 分类: {category}
⏰ 时间: {time_str}

📰 内容:
{content}

🤖 AI分析:
{ai_analysis}

---
⚡ 即时推送系统"""
        
        return message
    
    def _format_scheduled_message(self, news_list: List[Dict[str, Any]], time_range: str) -> str:
        """格式化定时推送消息"""
        total_count = len(news_list)
        
        # 按重要性分组统计
        importance_stats = {}
        for news in news_list:
            importance = news.get('importance', 1)
            importance_stats[importance] = importance_stats.get(importance, 0) + 1
        
        # 按分类统计
        category_stats = {}
        for news in news_list:
            category = news.get('category', '其他新闻')
            category_stats[category] = category_stats.get(category, 0) + 1
        
        # 构建消息头部
        message = f"""📊 定时新闻汇总 - {time_range}

📈 统计信息:
• 总计: {total_count} 条新闻
"""
        
        # 添加重要性统计
        if importance_stats:
            message += "• 重要性分布: "
            for importance in sorted(importance_stats.keys(), reverse=True):
                count = importance_stats[importance]
                stars = '⭐' * importance
                message += f"{stars}({count}条) "
            message += "\n"
        
        # 添加分类统计
        if category_stats:
            message += "• 分类分布: "
            for category, count in category_stats.items():
                message += f"{category}({count}条) "
            message += "\n"
        
        message += "\n📰 重要新闻详情:\n"
        
        # 添加新闻详情（只显示前5条最重要的）
        sorted_news = sorted(news_list, key=lambda x: x.get('importance', 1), reverse=True)
        for i, news in enumerate(sorted_news[:5], 1):
            importance = news.get('importance', 1)
            category = news.get('category', '其他新闻')
            stars = '⭐' * importance
            title = extract_news_title(news['content'])
            ai_analysis = news.get('ai_analysis', '')
            
            message += f"\n{i}. {stars} [{category}]\n"
            message += f"   {title}\n"
            if ai_analysis and not ai_analysis.startswith('AI分析失败'):
                message += f"   🤖 {ai_analysis[:100]}...\n"
        
        if len(sorted_news) > 5:
            message += f"\n... 还有 {len(sorted_news) - 5} 条新闻\n"
        
        message += f"\n---\n⏰ 定时推送系统 - {datetime.now().strftime('%H:%M:%S')}"
        
        return message
