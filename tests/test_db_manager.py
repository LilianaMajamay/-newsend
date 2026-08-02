"""数据库管理器测试（使用伪连接，不依赖真实 MySQL）"""

from datetime import datetime

from src.database.db_manager import DatabaseManager


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = rows if rows is not None else []
        self.last_sql = None
        self.last_params = None

    def execute(self, sql, params=None):
        self.last_sql = sql
        self.last_params = params

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows

    def close(self):
        pass


class FakeConnection:
    open = True

    def __init__(self, rows=None):
        self._cursor = FakeCursor(rows)

    def cursor(self, *args, **kwargs):
        return self._cursor

    def close(self):
        self.open = False


def make_db_manager(rows=None, monkeypatch=None):
    db = DatabaseManager()
    connection = FakeConnection(rows)
    if monkeypatch is not None:
        monkeypatch.setattr(db, "get_connection", lambda: connection)
    return db, connection


def test_is_news_exists_true(monkeypatch):
    db, _ = make_db_manager(rows=[(1,)], monkeypatch=monkeypatch)
    assert db.is_news_exists("sina_123") is True


def test_is_news_exists_false(monkeypatch):
    db, _ = make_db_manager(rows=[], monkeypatch=monkeypatch)
    assert db.is_news_exists("sina_123") is False


def test_is_news_exists_empty_id(monkeypatch):
    db, _ = make_db_manager(rows=[(1,)], monkeypatch=monkeypatch)
    assert db.is_news_exists("") is False


def test_get_news_in_timerange(monkeypatch):
    rows = [
        {
            "news_id": "sina_1",
            "content": "央行降准",
            "time": datetime(2026, 8, 2, 10, 1),
            "category": "经济新闻",
            "importance": 4,
            "ai_analysis": "利好",
        }
    ]
    db, connection = make_db_manager(rows=rows, monkeypatch=monkeypatch)
    result = db.get_news_in_timerange(
        datetime(2026, 8, 2, 10, 0), datetime(2026, 8, 2, 10, 5)
    )
    assert len(result) == 1
    assert result[0]["id"] == "sina_1"
    assert result[0]["importance"] == 4
    # 查询参数应该包含时间范围和重要性下限
    sql, params = connection._cursor.last_sql, connection._cursor.last_params
    assert "importance >= %s" in sql
    assert params[2] == 1
