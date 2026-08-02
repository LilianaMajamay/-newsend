"""
WxPusher推送客户端
"""

import time
from typing import Any

from wxpusher import WxPusher

from config import WXPUSHER_TOKEN, WXPUSHER_UID
from src.utils.logger import log


class WxPusherClient:
    """WxPusher推送客户端"""
    
    def __init__(self):
        self.token = WXPUSHER_TOKEN
        self.uid = WXPUSHER_UID
    
    def send_message(
        self, content: str, summary: str | None = None, content_type: int = 1,
        retry_times: int = 3, backoff_seconds: float = 2.0,
    ) -> bool:
        """发送消息，失败时按指数退避重试"""
        if not summary:
            summary = content[:50] + "..." if len(content) > 50 else content

        for attempt in range(retry_times):
            try:
                result = WxPusher.send_message(
                    content=content,
                    summary=summary,
                    content_type=content_type,  # 1-文本，2-html，3-markdown
                    token=self.token,
                    uids=[self.uid]
                )

                if result and result.get('success'):
                    log("✅ 消息推送成功")
                    return True

                log(f"❌ 消息推送失败: {result}")
            except Exception as e:
                log(f"❌ 消息推送异常: {e}")

            if attempt < retry_times - 1:
                wait = backoff_seconds * (2 ** attempt)
                log(f"⏰ 消息推送重试（第 {attempt + 1} 次），等待 {wait:.0f} 秒")
                time.sleep(wait)

        log(f"❌ 消息推送最终失败（已重试 {retry_times} 次）")
        return False
    
    def send_html_message(self, html_content: str, summary: str | None = None) -> bool:
        """发送HTML格式消息"""
        return self.send_message(html_content, summary, content_type=2)
    
    def send_markdown_message(self, markdown_content: str, summary: str | None = None) -> bool:
        """发送Markdown格式消息"""
        return self.send_message(markdown_content, summary, content_type=3)
    
    def send_batch_messages(self, messages: list[dict[str, Any]]) -> list[bool]:
        """批量发送消息"""
        results = []
        for message in messages:
            content = message.get('content', '')
            summary = message.get('summary', '')
            content_type = message.get('content_type', 1)
            
            result = self.send_message(content, summary, content_type)
            results.append(result)
        
        return results
