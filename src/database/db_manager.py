"""
数据库管理模块（SQLite 轻量实现）

使用 Python 标准库 sqlite3，单文件存储，零外部依赖。
- WAL 模式 + busy_timeout：支持多进程并发读写
- 首次连接自动建表，无需手工初始化
- 对外 API 与原 MySQL 版本保持一致
"""

import datetime
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from config import SQLITE_DB_PATH
from src.utils.logger import log

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS news_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    news_id TEXT NOT NULL UNIQUE,
    content TEXT NOT NULL,
    `time` TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '其他新闻',
    importance INTEGER NOT NULL DEFAULT 1,
    ai_analysis TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_news_time ON news_records(`time`);
CREATE INDEX IF NOT EXISTS idx_news_created_at ON news_records(created_at);

CREATE TABLE IF NOT EXISTS stock_industry_boards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    board_name TEXT NOT NULL,
    update_date TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_industry_update_date ON stock_industry_boards(update_date);

CREATE TABLE IF NOT EXISTS stock_concept_boards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    board_name TEXT NOT NULL,
    update_date TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_concept_update_date ON stock_concept_boards(update_date);
"""


class DatabaseManager:
    """数据库管理器（SQLite）"""

    def __init__(self, db_path: str = None):
        self.db_path = str(db_path) if db_path else SQLITE_DB_PATH
        self.connection: Optional[sqlite3.Connection] = None

    def create_connection(self) -> Optional[sqlite3.Connection]:
        """创建数据库连接（自动建库建表）"""
        try:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            # isolation_level=None：自动提交模式，保证多进程间写入立即可见
            connection = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
            connection.row_factory = sqlite3.Row
            # 多进程并发优化
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=5000")
            connection.execute("PRAGMA synchronous=NORMAL")
            connection.executescript(SCHEMA_SQL)
            log(f"✅ 数据库连接成功: {self.db_path}")
            return connection
        except Exception as e:
            log(f"❌ 数据库连接失败 {self.db_path}: {e}")
            return None

    def get_connection(self) -> Optional[sqlite3.Connection]:
        """获取数据库连接（单例模式）"""
        if self.connection is None:
            self.connection = self.create_connection()
        return self.connection

    def close_connection(self):
        """关闭数据库连接"""
        if self.connection is not None:
            self.connection.close()
            self.connection = None
            log("🔒 数据库连接已关闭")

    def get_board_list(self) -> Dict[str, List[str]]:
        """从数据库获取板块列表"""
        try:
            connection = self.get_connection()
            if not connection:
                return {'industry_boards': [], 'concept_boards': []}

            today = datetime.datetime.now().date().strftime('%Y-%m-%d')

            industry_boards = [
                row[0] for row in connection.execute(
                    "SELECT board_name FROM stock_industry_boards WHERE update_date = ? LIMIT 50",
                    (today,),
                ).fetchall()
            ]
            concept_boards = [
                row[0] for row in connection.execute(
                    "SELECT board_name FROM stock_concept_boards WHERE update_date = ? LIMIT 50",
                    (today,),
                ).fetchall()
            ]

            return {
                'industry_boards': industry_boards,
                'concept_boards': concept_boards,
            }

        except Exception as e:
            log(f"❌ 获取板块列表失败: {e}")
            return {'industry_boards': [], 'concept_boards': []}

    def save_news(self, news_data: Dict) -> bool:
        """保存新闻到数据库（news_id 冲突时更新内容与AI分析）"""
        try:
            connection = self.get_connection()
            if not connection:
                return False

            now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            connection.execute(
                """
                INSERT INTO news_records (
                    news_id, content, `time`, category, importance,
                    ai_analysis, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(news_id) DO UPDATE SET
                    content = excluded.content,
                    category = excluded.category,
                    importance = excluded.importance,
                    ai_analysis = excluded.ai_analysis,
                    updated_at = excluded.updated_at
                """,
                (
                    news_data.get('id', ''),
                    news_data.get('content', ''),
                    news_data.get('time', ''),
                    news_data.get('category', '其他新闻'),
                    news_data.get('importance', 1),
                    news_data.get('ai_analysis', ''),
                    now,
                    now,
                ),
            )
            return True

        except Exception as e:
            log(f"❌ 保存新闻失败: {e}")
            return False

    def is_news_exists(self, news_id: str, hours: int = 24) -> bool:
        """检查新闻在指定时间窗口内是否已入库（用于跨进程去重）"""
        if not news_id:
            return False
        try:
            connection = self.get_connection()
            if not connection:
                return False

            row = connection.execute(
                """
                SELECT 1 FROM news_records
                WHERE news_id = ? AND created_at >= datetime('now', 'localtime', ?)
                LIMIT 1
                """,
                (news_id, f"-{hours} hours"),
            ).fetchone()
            return row is not None

        except Exception as e:
            log(f"❌ 检查新闻是否存在失败: {e}")
            return False

    def get_news_in_timerange(
        self,
        start_time: datetime.datetime,
        end_time: datetime.datetime,
        min_importance: int = 1,
        limit: int = 100,
    ) -> List[Dict]:
        """获取指定时间范围内的新闻"""
        try:
            connection = self.get_connection()
            if not connection:
                return []

            rows = connection.execute(
                """
                SELECT news_id, content, `time`, category, importance, ai_analysis
                FROM news_records
                WHERE `time` BETWEEN ? AND ? AND importance >= ?
                ORDER BY importance DESC, `time` DESC
                LIMIT ?
                """,
                (
                    start_time.strftime('%Y-%m-%d %H:%M:%S'),
                    end_time.strftime('%Y-%m-%d %H:%M:%S'),
                    min_importance,
                    limit,
                ),
            ).fetchall()

            # 统一字段名，兼容下游 news['id'] 的取法
            normalized = []
            for row in rows:
                item = dict(row)
                item['id'] = item.pop('news_id')
                normalized.append(item)
            return normalized

        except Exception as e:
            log(f"❌ 获取时间范围新闻失败: {e}")
            return []

    def get_recent_news(self, hours: int = 24, limit: int = 100) -> List[Dict]:
        """获取最近的新闻记录"""
        try:
            connection = self.get_connection()
            if not connection:
                return []

            rows = connection.execute(
                """
                SELECT * FROM news_records
                WHERE created_at >= datetime('now', 'localtime', ?)
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (f"-{hours} hours", limit),
            ).fetchall()
            return [dict(row) for row in rows]

        except Exception as e:
            log(f"❌ 获取最近新闻失败: {e}")
            return []

    def get_news_stats(self, days: int = 7) -> Dict:
        """获取新闻统计信息"""
        try:
            connection = self.get_connection()
            if not connection:
                return {}

            hours_offset = f"-{days * 24} hours"

            total_count = connection.execute(
                """
                SELECT COUNT(*) FROM news_records
                WHERE created_at >= datetime('now', 'localtime', ?)
                """,
                (hours_offset,),
            ).fetchone()[0]

            category_rows = connection.execute(
                """
                SELECT category, COUNT(*) FROM news_records
                WHERE created_at >= datetime('now', 'localtime', ?)
                GROUP BY category
                ORDER BY COUNT(*) DESC
                """,
                (hours_offset,),
            ).fetchall()
            category_stats = {row[0]: row[1] for row in category_rows}

            importance_rows = connection.execute(
                """
                SELECT importance, COUNT(*) FROM news_records
                WHERE created_at >= datetime('now', 'localtime', ?)
                GROUP BY importance
                ORDER BY importance DESC
                """,
                (hours_offset,),
            ).fetchall()
            importance_stats = {row[0]: row[1] for row in importance_rows}

            return {
                'total_count': total_count,
                'category_stats': category_stats,
                'importance_stats': importance_stats,
                'days': days,
            }

        except Exception as e:
            log(f"❌ 获取新闻统计失败: {e}")
            return {}

    def cleanup_old_news(self, days: int = 30) -> int:
        """清理旧新闻记录"""
        try:
            connection = self.get_connection()
            if not connection:
                return 0

            cursor = connection.execute(
                """
                DELETE FROM news_records
                WHERE created_at < datetime('now', 'localtime', ?)
                """,
                (f"-{days} days",),
            )
            deleted_count = cursor.rowcount

            if deleted_count > 0:
                log(f"🧹 清理了 {deleted_count} 条 {days} 天前的旧新闻记录")

            return deleted_count

        except Exception as e:
            log(f"❌ 清理旧新闻失败: {e}")
            return 0
