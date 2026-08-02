"""
时间处理工具
"""

from datetime import datetime, timedelta
from typing import Tuple


def get_time_range(minutes_ago: int = 5) -> Tuple[datetime, datetime]:
    """获取时间范围"""
    end_time = datetime.now()
    start_time = end_time - timedelta(minutes=minutes_ago)
    return start_time, end_time


def format_time_range(start_time: datetime, end_time: datetime) -> str:
    """格式化时间范围为字符串"""
    start_str = start_time.strftime('%H:%M')
    end_str = end_time.strftime('%H:%M')
    return f"{start_str}-{end_str}"


def get_current_time_slot(interval_minutes: int = 5) -> str:
    """获取当前时间段标识"""
    now = datetime.now()
    # 将时间对齐到指定间隔
    minutes = (now.minute // interval_minutes) * interval_minutes
    slot_time = now.replace(minute=minutes, second=0, microsecond=0)
    return slot_time.strftime('%H:%M')


def is_in_time_range(target_time: datetime, start_time: datetime, end_time: datetime) -> bool:
    """检查时间是否在指定范围内"""
    return start_time <= target_time <= end_time


def get_next_scheduled_time(interval_minutes: int = 5, now: datetime = None) -> datetime:
    """获取下一个定时推送时间"""
    if now is None:
        now = datetime.now()
    # 计算下一个时间点
    next_minutes = ((now.minute // interval_minutes) + 1) * interval_minutes
    
    if next_minutes >= 60:
        next_hour = now.hour + 1
        next_minutes = 0
    else:
        next_hour = now.hour
    
    next_time = now.replace(hour=next_hour, minute=next_minutes, second=0, microsecond=0)
    
    # 如果跨天了
    if next_hour >= 24:
        next_time = next_time.replace(hour=0) + timedelta(days=1)
    
    return next_time


def format_duration(seconds: int) -> str:
    """格式化持续时间"""
    if seconds < 60:
        return f"{seconds}秒"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        if remaining_seconds == 0:
            return f"{minutes}分钟"
        else:
            return f"{minutes}分{remaining_seconds}秒"
    else:
        hours = seconds // 3600
        remaining_minutes = (seconds % 3600) // 60
        if remaining_minutes == 0:
            return f"{hours}小时"
        else:
            return f"{hours}小时{remaining_minutes}分钟"


def get_time_ago_string(target_time: datetime) -> str:
    """获取相对时间字符串（多久前）"""
    now = datetime.now()
    diff = now - target_time
    
    if diff.days > 0:
        return f"{diff.days}天前"
    elif diff.seconds >= 3600:
        hours = diff.seconds // 3600
        return f"{hours}小时前"
    elif diff.seconds >= 60:
        minutes = diff.seconds // 60
        return f"{minutes}分钟前"
    else:
        return "刚刚"


def is_business_hours(check_time: datetime = None) -> bool:
    """检查是否在工作时间内（9:00-18:00）"""
    if check_time is None:
        check_time = datetime.now()
    
    hour = check_time.hour
    return 9 <= hour < 18


def is_trading_hours(check_time: datetime = None) -> bool:
    """检查是否在股市交易时间内"""
    if check_time is None:
        check_time = datetime.now()
    
    # 检查是否是工作日（周一到周五）
    if check_time.weekday() >= 5:  # 周六、周日
        return False
    
    hour = check_time.hour
    minute = check_time.minute
    
    # 上午交易时间：9:30-11:30
    morning_start = (9, 30)
    morning_end = (11, 30)
    
    # 下午交易时间：13:00-15:00
    afternoon_start = (13, 0)
    afternoon_end = (15, 0)
    
    current_time = (hour, minute)
    
    return (morning_start <= current_time <= morning_end or 
            afternoon_start <= current_time <= afternoon_end)
