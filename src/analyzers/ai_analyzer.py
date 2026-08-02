"""
AI新闻分析模块

直接通过 HTTP 调用 DeepSeek Chat Completions 接口（OpenAI 兼容），
不再依赖 langchain，降低依赖体积和启动开销。
"""

import hashlib
import queue
import threading
import time
from typing import Any

import requests

from config import (
    AI_CACHE_EXPIRE_TIME,
    AI_MAX_TOKENS,
    AI_MODEL,
    AI_TIMEOUT,
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    ENABLE_AI_CACHE,
    ENABLE_LOCAL_ANALYSIS,
)
from src.core.cache_manager import CacheManager
from src.utils.logger import log

from .local_analyzer import LocalAnalyzer


class AIAnalyzer:
    """AI新闻分析器"""

    BOARD_CACHE_TTL = 600  # 板块数据缓存时间（秒），板块按天更新，无需每条新闻都查库

    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
        self.local_analyzer = LocalAnalyzer()
        self.api_key = DEEPSEEK_API_KEY
        self.api_url = f"{DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions"
        self._board_cache: dict[str, list] = {}
        self._board_cache_time: float = 0

    def analyze_single_news(self, news_data: dict[str, Any]) -> dict[str, Any]:
        """分析单条新闻的影响（带缓存优化）"""
        try:
            news_content = news_data['content']

            # 生成内容哈希用于缓存
            content_hash = hashlib.md5(news_content.encode('utf-8')).hexdigest()

            # 检查缓存
            if ENABLE_AI_CACHE:
                cached_result = self.cache_manager.get_ai_analysis(content_hash, AI_CACHE_EXPIRE_TIME)
                if cached_result:
                    log("🔄 使用AI分析缓存结果")
                    return {**news_data, 'ai_analysis': cached_result}

            # 获取板块数据（用于 AI 分析上下文）
            board_list = self._get_board_list()

            # 进行AI分析
            ai_analysis = self.analyze_news_impact(news_content, board_list)

            # 缓存结果
            if ENABLE_AI_CACHE and ai_analysis and not ai_analysis.startswith('AI分析失败'):
                self.cache_manager.set_ai_analysis(content_hash, ai_analysis)
                log("💾 AI分析结果已缓存")

            return {**news_data, 'ai_analysis': ai_analysis}

        except Exception as e:
            log(f"❌ 单条新闻分析失败: {e}")
            return {**news_data, 'ai_analysis': f'AI分析失败: {e!s}'}

    def _get_board_list(self) -> dict[str, list]:
        """获取板块列表（带 TTL 缓存），失败时返回空列表"""
        now = time.time()
        if self._board_cache and now - self._board_cache_time < self.BOARD_CACHE_TTL:
            return self._board_cache

        try:
            from src.database.db_manager import DatabaseManager
            boards = DatabaseManager().get_board_list()
            self._board_cache = boards
            self._board_cache_time = now
            return boards
        except Exception as e:
            log(f"❌ 获取板块数据失败: {e}")
            return {'industry_boards': [], 'concept_boards': []}

    def _call_deepseek(self, prompt: str) -> str | None:
        """调用 DeepSeek Chat Completions 接口"""
        if not self.api_key:
            log("❌ 未配置 DeepSeek API Key")
            return None

        payload = {
            "model": AI_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": AI_MAX_TOKENS,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        response = requests.post(self.api_url, json=payload, headers=headers, timeout=AI_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return content.strip() if content else None

    def analyze_news_impact(self, news_content: str, board_list: dict[str, list]) -> str:
        """使用 DeepSeek AI 分析新闻对 A股市场的影响"""
        try:
            if not self.api_key:
                return self._local_fallback(news_content, board_list)

            # 简化提示词，减少处理时间
            industry_boards_str = "、".join(board_list.get('industry_boards', [])[:15])
            concept_boards_str = "、".join(board_list.get('concept_boards', [])[:15])

            prompt = f"""分析财经新闻：{news_content[:300]}

简要回答：
1. 市场影响（利好/利空/中性）
2. 相关板块：{industry_boards_str[:200]} {concept_boards_str[:200]}

100字以内。"""

            result = self._call_deepseek(prompt)
            if result:
                return result

            log("⚠️ AI未返回有效结果，使用本地分析")
            return self._local_fallback(news_content, board_list)

        except Exception as e:
            log(f"❌ AI分析失败，使用本地分析: {e}")
            return self._local_fallback(news_content, board_list)

    def _local_fallback(self, news_content: str, board_list: dict[str, list]) -> str:
        """本地分析降级，受 ENABLE_LOCAL_ANALYSIS 开关控制"""
        if not ENABLE_LOCAL_ANALYSIS:
            return "AI分析失败: 已禁用本地分析降级"
        return self.local_analyzer.analyze_news_impact_local(news_content, board_list)

    def analyze_single_news_with_timeout(
        self, news_data: dict[str, Any], timeout: int = 25
    ) -> dict[str, Any]:
        """带超时的单条新闻分析"""
        result_queue = queue.Queue()

        def analyze_worker():
            try:
                result = self.analyze_single_news(news_data)
                result_queue.put(result)
            except Exception as e:
                result_queue.put({**news_data, 'ai_analysis': f'分析超时: {e!s}'})

        # 启动分析线程
        thread = threading.Thread(target=analyze_worker, daemon=True)
        thread.start()

        # 等待结果或超时
        try:
            return result_queue.get(timeout=timeout)
        except queue.Empty:
            log(f"⏰ AI分析超时({timeout}秒)，使用本地分析")
            return {
                **news_data,
                'ai_analysis': self._local_fallback(
                    news_data['content'],
                    {'industry_boards': [], 'concept_boards': []}
                )
            }
