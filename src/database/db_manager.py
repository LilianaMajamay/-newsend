"""
数据库管理模块
"""

import pymysql
import datetime
from typing import Dict, List, Optional
from config import DB_HOST, DB_USERS, DB_PASSWORD, DB_NAME, DB_CHARSET
from src.utils.logger import log


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.host = DB_HOST
        self.users = DB_USERS
        self.password = DB_PASSWORD
        self.database = DB_NAME
        self.charset = DB_CHARSET
        self.connection = None
    
    def create_connection(self) -> Optional[pymysql.Connection]:
        """创建数据库连接"""
        for user in self.users:
            try:
                connection = pymysql.connect(
                    host=self.host,
                    user=user,
                    password=self.password,
                    database=self.database,
                    charset=self.charset,
                    autocommit=True
                )
                log(f"✅ 数据库连接成功: {user}@{self.host}")
                return connection
            except Exception as e:
                log(f"❌ 数据库连接失败 {user}@{self.host}: {e}")
                continue
        
        log("❌ 所有数据库连接尝试失败")
        return None
    
    def get_connection(self) -> Optional[pymysql.Connection]:
        """获取数据库连接（单例模式）"""
        if not self.connection or not self.connection.open:
            self.connection = self.create_connection()
        return self.connection
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection and self.connection.open:
            self.connection.close()
            log("🔒 数据库连接已关闭")
    
    def get_board_list(self) -> Dict[str, List[str]]:
        """从数据库获取板块列表"""
        try:
            connection = self.get_connection()
            if not connection:
                return {'industry_boards': [], 'concept_boards': []}
            
            cursor = connection.cursor()
            today = datetime.datetime.now().date()
            
            # 获取行业板块
            industry_sql = "SELECT board_name FROM stock_industry_boards WHERE update_date = %s LIMIT 50"
            cursor.execute(industry_sql, (today,))
            industry_boards = [row[0] for row in cursor.fetchall()]
            
            # 获取概念板块
            concept_sql = "SELECT board_name FROM stock_concept_boards WHERE update_date = %s LIMIT 50"
            cursor.execute(concept_sql, (today,))
            concept_boards = [row[0] for row in cursor.fetchall()]
            
            cursor.close()
            
            return {
                'industry_boards': industry_boards,
                'concept_boards': concept_boards
            }
            
        except Exception as e:
            log(f"❌ 获取板块列表失败: {e}")
            return {'industry_boards': [], 'concept_boards': []}
    
    def save_news(self, news_data: Dict) -> bool:
        """保存新闻到数据库"""
        try:
            connection = self.get_connection()
            if not connection:
                return False
            
            cursor = connection.cursor()
            
            sql = """
            INSERT INTO news_records (
                news_id, content, time, category, importance, 
                ai_analysis, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                content = VALUES(content),
                category = VALUES(category),
                importance = VALUES(importance),
                ai_analysis = VALUES(ai_analysis),
                updated_at = NOW()
            """
            
            values = (
                news_data.get('id', ''),
                news_data.get('content', ''),
                news_data.get('time', ''),
                news_data.get('category', ''),
                news_data.get('importance', 1),
                news_data.get('ai_analysis', ''),
                datetime.datetime.now()
            )
            
            cursor.execute(sql, values)
            cursor.close()
            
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

            cursor = connection.cursor()
            sql = """
            SELECT 1 FROM news_records
            WHERE news_id = %s AND created_at >= DATE_SUB(NOW(), INTERVAL %s HOUR)
            LIMIT 1
            """
            cursor.execute(sql, (news_id, hours))
            exists = cursor.fetchone() is not None
            cursor.close()
            return exists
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

            cursor = connection.cursor(pymysql.cursors.DictCursor)
            sql = """
            SELECT news_id, content, `time`, category, importance, ai_analysis
            FROM news_records
            WHERE `time` BETWEEN %s AND %s AND importance >= %s
            ORDER BY importance DESC, `time` DESC
            LIMIT %s
            """
            cursor.execute(sql, (
                start_time.strftime('%Y-%m-%d %H:%M:%S'),
                end_time.strftime('%Y-%m-%d %H:%M:%S'),
                min_importance,
                limit,
            ))
            results = cursor.fetchall()
            cursor.close()

            # 统一字段名，兼容下游 news['id'] 的取法
            normalized = []
            for row in results:
                row['id'] = row.pop('news_id')
                normalized.append(row)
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
            
            cursor = connection.cursor(pymysql.cursors.DictCursor)
            
            sql = """
            SELECT * FROM news_records 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL %s HOUR)
            ORDER BY created_at DESC
            LIMIT %s
            """
            
            cursor.execute(sql, (hours, limit))
            results = cursor.fetchall()
            cursor.close()
            
            return results
            
        except Exception as e:
            log(f"❌ 获取最近新闻失败: {e}")
            return []
    
    def get_news_stats(self, days: int = 7) -> Dict:
        """获取新闻统计信息"""
        try:
            connection = self.get_connection()
            if not connection:
                return {}
            
            cursor = connection.cursor()
            
            # 总数统计
            cursor.execute("""
                SELECT COUNT(*) as total_count 
                FROM news_records 
                WHERE created_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
            """, (days,))
            total_count = cursor.fetchone()[0]
            
            # 按分类统计
            cursor.execute("""
                SELECT category, COUNT(*) as count 
                FROM news_records 
                WHERE created_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                GROUP BY category
                ORDER BY count DESC
            """, (days,))
            category_stats = dict(cursor.fetchall())
            
            # 按重要性统计
            cursor.execute("""
                SELECT importance, COUNT(*) as count 
                FROM news_records 
                WHERE created_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                GROUP BY importance
                ORDER BY importance DESC
            """, (days,))
            importance_stats = dict(cursor.fetchall())
            
            cursor.close()
            
            return {
                'total_count': total_count,
                'category_stats': category_stats,
                'importance_stats': importance_stats,
                'days': days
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
            
            cursor = connection.cursor()
            
            sql = """
            DELETE FROM news_records 
            WHERE created_at < DATE_SUB(NOW(), INTERVAL %s DAY)
            """
            
            cursor.execute(sql, (days,))
            deleted_count = cursor.rowcount
            cursor.close()
            
            if deleted_count > 0:
                log(f"🧹 清理了 {deleted_count} 条 {days} 天前的旧新闻记录")
            
            return deleted_count
            
        except Exception as e:
            log(f"❌ 清理旧新闻失败: {e}")
            return 0
