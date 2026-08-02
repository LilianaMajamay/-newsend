"""
新闻推送系统 - 模块化版本主程序
"""

import signal
import time
from collections.abc import Callable
from datetime import datetime
from multiprocessing import Queue

# 导入配置
from config import (
    AI_ANALYSIS_THREADS,
    INSTANT_PUSH_COOLDOWN,
    INSTANT_PUSH_THRESHOLD,
    SCHEDULED_PUSH_THRESHOLD,
    STATS_INTERVAL,
    WORKER_CHECK_INTERVAL,
    WORKER_MAX_RESTARTS,
    WORKER_RESTART_WINDOW,
)

# 导入模块化组件
from src.database import DatabaseManager
from src.utils.logger import log
from src.workers import (
    AIAnalysisWorker,
    NewsCrawlerWorker,
    NewsProcessorWorker,
    ScheduledPushWorker,
)


class WorkerSpec:
    """工作进程规格：持有进程实例、创建工厂与重启状态"""

    def __init__(self, name: str, factory: Callable):
        self.name = name
        self.factory = factory
        self.worker = None
        self.restart_count = 0
        self.last_restart = 0.0


class NewsSystem:
    """新闻推送系统主类"""

    def __init__(self):
        # 进程间通信队列
        self.instant_news_queue = Queue()
        self.scheduled_news_queue = Queue()
        self.ai_analysis_queue = Queue()
        self.analyzed_news_queue = Queue()

        # 工作进程列表
        self.worker_specs: list[WorkerSpec] = []
        self.running = False

        # 初始化数据库管理器（用于主进程）
        self.db_manager = DatabaseManager()

    def start(self):
        """启动系统"""
        log("🚀 启动新闻推送系统...")
        log("📊 配置信息:")
        log(f"├─ AI分析并发线程数: {AI_ANALYSIS_THREADS}")
        log(f"├─ 即时推送阈值: {INSTANT_PUSH_THRESHOLD}星")
        log(f"├─ 定时推送阈值: {SCHEDULED_PUSH_THRESHOLD}星")
        log(f"└─ 推送冷却时间: {INSTANT_PUSH_COOLDOWN}秒")

        # 设置信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self.running = True

        try:
            # 测试数据库连接
            if not self._test_database():
                log("❌ 数据库连接失败，系统无法启动")
                return

            # 启动工作进程
            self._start_workers()

            # 主循环
            self._main_loop()

        except KeyboardInterrupt:
            log("\n⚠️ 收到中断信号，正在关闭系统...")
        except Exception as e:
            log(f"❌ 系统异常: {e}")
        finally:
            self.stop()

    def stop(self):
        """停止系统"""
        log("🛑 正在停止新闻推送系统...")

        self.running = False

        # 停止所有工作进程
        for spec in self.worker_specs:
            worker = spec.worker
            if worker and worker.is_running():
                worker.stop()

        # 等待所有进程结束
        for spec in self.worker_specs:
            worker = spec.worker
            if worker and worker.process and worker.process.is_alive():
                worker.process.join(timeout=5)

        # 关闭数据库连接
        self.db_manager.close_connection()

        log("✅ 新闻推送系统已停止")

    def _test_database(self) -> bool:
        """测试数据库连接"""
        try:
            connection = self.db_manager.get_connection()
            if connection:
                log("✅ 数据库连接测试成功")
                return True
            log("❌ 数据库连接测试失败")
            return False
        except Exception as e:
            log(f"❌ 数据库连接测试异常: {e}")
            return False

    def _start_workers(self):
        """启动工作进程"""
        log("🚀 启动工作进程...")

        # 1. 即时新闻爬取进程
        self.worker_specs.append(WorkerSpec(
            "instant_crawler",
            lambda: NewsCrawlerWorker("instant_crawler", "instant", self.instant_news_queue),
        ))
        # 2. 定时新闻爬取进程
        self.worker_specs.append(WorkerSpec(
            "scheduled_crawler",
            lambda: NewsCrawlerWorker("scheduled_crawler", "scheduled", self.scheduled_news_queue),
        ))
        # 3. 即时新闻处理进程
        self.worker_specs.append(WorkerSpec(
            "instant_processor",
            lambda: NewsProcessorWorker("instant_processor", self.instant_news_queue),
        ))
        # 4. 定时新闻处理进程
        self.worker_specs.append(WorkerSpec(
            "scheduled_processor",
            lambda: NewsProcessorWorker(
                "scheduled_processor", self.scheduled_news_queue, self.ai_analysis_queue
            ),
        ))
        # 5. AI分析进程
        self.worker_specs.append(WorkerSpec(
            "ai_analyzer",
            lambda: AIAnalysisWorker("ai_analyzer", self.ai_analysis_queue, self.analyzed_news_queue),
        ))
        # 6. 定时推送进程
        self.worker_specs.append(WorkerSpec(
            "scheduled_pusher",
            lambda: ScheduledPushWorker("scheduled_pusher", self.analyzed_news_queue),
        ))

        for spec in self.worker_specs:
            spec.worker = spec.factory()
            spec.worker.start()

        log(f"✅ 成功启动 {len(self.worker_specs)} 个工作进程")

    def _main_loop(self):
        """主循环"""
        log("🔄 进入主循环...")

        last_stats_time = time.time()
        last_check_time = time.time()

        while self.running:
            try:
                current_time = time.time()

                # 定期显示统计信息
                if current_time - last_stats_time > STATS_INTERVAL:
                    self._show_stats()
                    last_stats_time = current_time

                # 定期检查工作进程状态（异常退出时自动重启）
                if current_time - last_check_time > WORKER_CHECK_INTERVAL:
                    self._check_workers()
                    last_check_time = current_time

                time.sleep(5)  # 主循环每5秒检查一次

            except Exception as e:
                log(f"❌ 主循环异常: {e}")
                time.sleep(5)

    def _check_workers(self):
        """检查工作进程状态，对异常退出的进程进行自动重启"""
        now = time.time()

        for spec in self.worker_specs:
            worker = spec.worker
            if worker and worker.is_running():
                continue

            if worker is not None:
                log(f"⚠️ 工作进程已停止: {spec.name}")

            # 距上次重启超过窗口则清零计数，避免历史失败影响后续恢复
            if now - spec.last_restart > WORKER_RESTART_WINDOW:
                spec.restart_count = 0

            if spec.restart_count < WORKER_MAX_RESTARTS:
                log(f"🔄 尝试重启工作进程: {spec.name} (第 {spec.restart_count + 1} 次)")
                try:
                    spec.worker = spec.factory()
                    spec.worker.start()
                    spec.restart_count += 1
                    spec.last_restart = now
                except Exception as e:
                    log(f"❌ 重启工作进程失败: {spec.name} - {e}")
                    spec.last_restart = now
            else:
                log(f"❌ 工作进程 {spec.name} 重启次数超限（{WORKER_MAX_RESTARTS} 次），放弃自动重启")

    def _show_stats(self):
        """显示统计信息"""
        try:
            running = [s for s in self.worker_specs if s.worker and s.worker.is_running()]

            log(f"""
📊 系统状态 - {datetime.now().strftime('%H:%M:%S')}
├─ 工作进程: {len(running)}/{len(self.worker_specs)} 个运行中
├─ 队列状态:
│  ├─ 即时新闻队列: {self.instant_news_queue.qsize()} 条
│  ├─ 定时新闻队列: {self.scheduled_news_queue.qsize()} 条
│  ├─ AI分析队列: {self.ai_analysis_queue.qsize()} 条
│  └─ 已分析队列: {self.analyzed_news_queue.qsize()} 条
├─ 运行进程:""")

            for spec in running:
                log(f"│  ├─ {spec.name}: 运行中")

            log("└─ 系统运行: 正常")

        except Exception as e:
            log(f"❌ 显示统计信息失败: {e}")

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        log(f"\n⚠️ 收到信号 {signum}")
        self.running = False


def main():
    """主函数"""
    log("=" * 50)
    log("🎯 新闻推送系统 v2.1 (模块化版本)")
    log("=" * 50)

    # 创建并启动系统
    system = NewsSystem()
    system.start()


if __name__ == "__main__":
    main()
