"""
文本处理工具
"""

import re
from typing import List


def extract_news_title(content: str, max_length: int = 50) -> str:
    """从新闻内容中提取标题"""
    if not content:
        return "无标题"
    
    # 清理内容
    content = content.strip()
    
    # 尝试提取第一句话作为标题
    sentences = re.split(r'[。！？\n]', content)
    if sentences and sentences[0]:
        title = sentences[0].strip()
        if len(title) > max_length:
            title = title[:max_length] + "..."
        return title
    
    # 如果没有句号，直接截取前面部分
    if len(content) > max_length:
        return content[:max_length] + "..."
    
    return content


def format_news_content(content: str, max_length: int = 300) -> str:
    """格式化新闻内容"""
    if not content:
        return ""
    
    # 清理多余的空白字符
    content = re.sub(r'\s+', ' ', content.strip())
    
    # 如果内容过长，进行截取
    if len(content) > max_length:
        content = content[:max_length] + "..."
    
    return content


def clean_text(text: str) -> str:
    """清理文本中的特殊字符"""
    if not text:
        return ""
    
    # 移除HTML标签
    text = re.sub(r'<[^>]+>', '', text)
    
    # 移除多余的空白字符
    text = re.sub(r'\s+', ' ', text.strip())
    
    # 移除特殊字符（保留中文、英文、数字、基本标点）
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s\.,;:!?()（）【】""''、。，；：！？]', '', text)
    
    return text


def extract_keywords(text: str, min_length: int = 2) -> list:
    """提取文本关键词"""
    if not text:
        return []
    
    # 简单的关键词提取（基于词频）
    import jieba
    
    try:
        # 分词
        words = jieba.lcut(text)
        
        # 过滤停用词和短词
        stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        keywords = [word for word in words if len(word) >= min_length and word not in stop_words]
        
        # 统计词频
        word_count = {}
        for word in keywords:
            word_count[word] = word_count.get(word, 0) + 1
        
        # 按词频排序，返回前10个
        sorted_words = sorted(word_count.items(), key=lambda x: x[1], reverse=True)
        return [word for word, count in sorted_words[:10]]
        
    except ImportError:
        # 如果没有jieba，使用简单的方法
        words = re.findall(r'[\u4e00-\u9fa5]{2,}', text)
        return list(set(words))[:10]


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """截断文本到指定长度"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def highlight_keywords(text: str, keywords: list, highlight_format: str = "**{}**") -> str:
    """在文本中高亮关键词"""
    if not text or not keywords:
        return text
    
    for keyword in keywords:
        if keyword in text:
            highlighted = highlight_format.format(keyword)
            text = text.replace(keyword, highlighted)
    
    return text