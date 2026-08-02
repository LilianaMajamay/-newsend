"""定时推送进程的合并逻辑测试（不依赖数据库）"""

from src.workers.scheduled_push_worker import ScheduledPushWorker


def test_merge_ai_analysis_uses_db_result_first():
    worker = ScheduledPushWorker("test")
    worker.news_buffer = [
        {"id": "n1", "ai_analysis": "缓冲区分析"},
    ]
    news_list = [
        {"id": "n1", "content": "央行降准", "time": "10:01", "category": "经济", "importance": 4, "ai_analysis": "数据库分析"},
        {"id": "n2", "content": "普通新闻", "time": "10:02", "category": "社会", "importance": 1},
    ]
    merged = worker._merge_ai_analysis(news_list)
    assert len(merged) == 1  # n2 重要性 1 低于阈值被过滤
    assert merged[0]["id"] == "n1"
    assert merged[0]["ai_analysis"] == "数据库分析"  # 数据库结果优先


def test_merge_ai_analysis_fills_from_buffer():
    worker = ScheduledPushWorker("test")
    worker.news_buffer = [
        {"id": "n1", "ai_analysis": "缓冲区分析"},
    ]
    news_list = [
        {"id": "n1", "content": "央行降准", "time": "10:01", "category": "经济", "importance": 4, "ai_analysis": ""},
    ]
    merged = worker._merge_ai_analysis(news_list)
    assert merged[0]["ai_analysis"] == "缓冲区分析"
