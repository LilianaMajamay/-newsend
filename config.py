"""
新闻推送系统配置文件

所有密钥类配置均支持环境变量覆盖（优先读取环境变量，未设置时使用下方默认值）。
也支持项目根目录下的 .env 文件（格式 KEY=VALUE，每行一条）。
"""

import os
from pathlib import Path


def _load_dotenv(path: str = ".env") -> None:
    """极简 .env 加载器，避免额外依赖"""
    env_file = Path(path)
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv()

# WxPusher配置
WXPUSHER_TOKEN = os.environ.get("WXPUSHER_TOKEN", "your-wxpusher-token")
WXPUSHER_UID = os.environ.get("WXPUSHER_UID", "your-wxpusher-uid")

# DeepSeek AI配置
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "your-deepseek-api-key")
DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
AI_MODEL = os.environ.get("AI_MODEL", "deepseek-v4-flash")
AI_MAX_TOKENS = int(os.environ.get("AI_MAX_TOKENS", "300"))
AI_TIMEOUT = int(os.environ.get("AI_TIMEOUT", "10"))

# 推送控制配置
INSTANT_PUSH_COOLDOWN = int(os.environ.get("INSTANT_PUSH_COOLDOWN", "30"))  # 即时推送冷却时间（秒）
CACHE_EXPIRE_TIME = int(os.environ.get("CACHE_EXPIRE_TIME", "3600"))  # 推送去重缓存过期时间（秒）
AI_CACHE_EXPIRE_TIME = int(os.environ.get("AI_CACHE_EXPIRE_TIME", "7200"))  # AI分析缓存过期时间（秒）

# 新闻重要性阈值
INSTANT_PUSH_THRESHOLD = int(os.environ.get("INSTANT_PUSH_THRESHOLD", "4"))  # 即时推送阈值（4星及以上）
SCHEDULED_PUSH_THRESHOLD = int(os.environ.get("SCHEDULED_PUSH_THRESHOLD", "2"))  # 定时推送阈值（2星及以上）

# 爬取配置
CRAWL_TIMEOUT = int(os.environ.get("CRAWL_TIMEOUT", "8"))  # 爬取超时时间（秒）
CRAWL_RETRY_TIMES = int(os.environ.get("CRAWL_RETRY_TIMES", "2"))  # 爬取重试次数
INSTANT_CRAWL_INTERVAL = int(os.environ.get("INSTANT_CRAWL_INTERVAL", "10"))  # 即时爬取间隔（秒）
SCHEDULED_CRAWL_INTERVAL = int(os.environ.get("SCHEDULED_CRAWL_INTERVAL", "300"))  # 定时爬取周期（秒）

# AI分析配置
AI_BATCH_SIZE = int(os.environ.get("AI_BATCH_SIZE", "5"))  # 批量分析大小
AI_BATCH_TIMEOUT = int(os.environ.get("AI_BATCH_TIMEOUT", "30"))  # 批量分析超时时间（秒）
AI_ANALYSIS_THREADS = int(os.environ.get("AI_ANALYSIS_THREADS", "3"))  # AI分析并发线程数

# 功能开关
ENABLE_AI_CACHE = os.environ.get("ENABLE_AI_CACHE", "true").lower() in ("1", "true", "yes")
ENABLE_LOCAL_ANALYSIS = os.environ.get("ENABLE_LOCAL_ANALYSIS", "true").lower() in ("1", "true", "yes")
ENABLE_BATCH_ANALYSIS = os.environ.get("ENABLE_BATCH_ANALYSIS", "true").lower() in ("1", "true", "yes")
# 快速推送：True 时即时推送不再等待 AI 分析，直接用本地分析结果推送；False 时等待 AI（带超时）
ENABLE_FAST_PUSH = os.environ.get("ENABLE_FAST_PUSH", "false").lower() in ("1", "true", "yes")

# 数据库配置
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USERS = [u.strip() for u in os.environ.get("DB_USERS", "root,123").split(",") if u.strip()]  # 数据库用户列表
DB_PASSWORD = os.environ.get("DB_PASSWORD", "your-db-password")
DB_NAME = os.environ.get("DB_NAME", "news_db")
DB_CHARSET = os.environ.get("DB_CHARSET", "utf8")

# 监控配置
STATS_INTERVAL = int(os.environ.get("STATS_INTERVAL", "60"))  # 统计显示间隔（秒）
WORKER_CHECK_INTERVAL = int(os.environ.get("WORKER_CHECK_INTERVAL", "10"))  # 进程健康检查间隔（秒）
WORKER_MAX_RESTARTS = int(os.environ.get("WORKER_MAX_RESTARTS", "5"))  # 单个进程最大自动重启次数
WORKER_RESTART_WINDOW = int(os.environ.get("WORKER_RESTART_WINDOW", "60"))  # 重启计数重置窗口（秒）

# 日志配置
LOG_DIR = os.environ.get("LOG_DIR", "logs")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
