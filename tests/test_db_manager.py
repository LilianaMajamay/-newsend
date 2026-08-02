"""数据库管理器测试（使用真实 SQLite 临时库，无需外部服务）"""

from datetime import datetime, timedelta

from src.database.db_manager import DatabaseManager


def make_db_manager(tmp_path) -> DatabaseManager:
    return DatabaseManager(str(tmp_path / "test_news.db"))


def make_news(news_id="sina_1", content="央行降准", time_str=None, importance=4):
    if time_str is None:
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "id": news_id,
        "content": content,
        "time": time_str,
        "category": "经济新闻",
        "importance": importance,
    }


def test_save_and_exists(tmp_path):
    db = make_db_manager(tmp_path)
    assert db.save_news(make_news("sina_1"))
    assert db.is_news_exists("sina_1")
    assert not db.is_news_exists("sina_999")
    db.close_connection()


def test_save_news_upsert(tmp_path):
    db = make_db_manager(tmp_path)
    db.save_news(make_news("sina_1", importance=3))
    db.save_news(make_news("sina_1", importance=5, content="更新后的内容"))
    rows = db.get_recent_news(hours=24)
    assert len(rows) == 1
    assert rows[0]["importance"] == 5
    assert rows[0]["content"] == "更新后的内容"
    db.close_connection()


def test_get_news_in_timerange(tmp_path):
    db = make_db_manager(tmp_path)
    now = datetime.now().replace(second=0, microsecond=0)
    db.save_news(make_news("sina_1", time_str=(now - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S"), importance=4))
    db.save_news(make_news("sina_2", time_str=now.strftime("%Y-%m-%d %H:%M:%S"), importance=1))

    result = db.get_news_in_timerange(
        now - timedelta(minutes=5),
        now + timedelta(minutes=1),
        min_importance=2,
    )
    assert [item["id"] for item in result] == ["sina_1"]
    assert result[0]["importance"] == 4
    db.close_connection()


def test_get_news_stats_and_cleanup(tmp_path):
    db = make_db_manager(tmp_path)
    db.save_news(make_news("sina_1"))
    db.save_news(make_news("sina_2", content="某地举办文化活动", importance=2))

    stats = db.get_news_stats(days=7)
    assert stats["total_count"] == 2
    assert stats["category_stats"]["经济新闻"] == 2

    # 清理 30 天前的数据不会影响今天的
    assert db.cleanup_old_news(days=30) == 0
    db.close_connection()


def test_board_list(tmp_path):
    db = make_db_manager(tmp_path)
    connection = db.get_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    connection.execute(
        "INSERT INTO stock_industry_boards (board_name, update_date) VALUES (?, ?)",
        ("银行", today),
    )
    connection.execute(
        "INSERT INTO stock_concept_boards (board_name, update_date) VALUES (?, ?)",
        ("人工智能", today),
    )
    boards = db.get_board_list()
    assert "银行" in boards["industry_boards"]
    assert "人工智能" in boards["concept_boards"]
    db.close_connection()
