"""
工作进程基类
"""

import time
import signal
from abc import ABC, abstractmethod
from multiprocessing import Process, Event
from src.utils.logger import log


class BaseWorker(ABC):
    """工作进程基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.stop_event = Event()
        self.process = None
    
    @abstractmethod
    def work_loop(self):
        """工作循环，子类需要实现"""
        pass
    
    def start(self):
        """启动工作进程"""
        if self.process and self.process.is_alive():
            log(f"⚠️ 工作进程 {self.name} 已在运行")
            return
        
        self.stop_event.clear()
        self.process = Process(target=self._run, name=self.name)
        self.process.start()
        log(f"🚀 启动工作进程: {self.name} (PID: {self.process.pid})")
    
    def stop(self):
        """停止工作进程"""
        if not self.process or not self.process.is_alive():
            log(f"⚠️ 工作进程 {self.name} 未在运行")
            return
        
        log(f"🛑 停止工作进程: {self.name}")
        self.stop_event.set()
        
        # 等待进程结束
        self.process.join(timeout=5)
        
        if self.process.is_alive():
            log(f"⚠️ 强制终止工作进程: {self.name}")
            self.process.terminate()
            self.process.join(timeout=2)
            
            if self.process.is_alive():
                log(f"❌ 无法终止工作进程: {self.name}")
        else:
            log(f"✅ 工作进程已停止: {self.name}")
    
    def is_running(self) -> bool:
        """检查工作进程是否在运行"""
        return self.process and self.process.is_alive()
    
    def _run(self):
        """进程运行入口"""
        # 设置信号处理
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        log(f"🔄 工作进程开始运行: {self.name}")
        
        try:
            self.work_loop()
        except KeyboardInterrupt:
            log(f"⚠️ 工作进程收到中断信号: {self.name}")
        except Exception as e:
            log(f"❌ 工作进程异常: {self.name} - {e}")
        finally:
            log(f"🔚 工作进程结束: {self.name}")
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        log(f"⚠️ 工作进程 {self.name} 收到信号 {signum}")
        self.stop_event.set()
    
    def sleep_with_check(self, seconds: float):
        """可中断的睡眠"""
        end_time = time.time() + seconds
        while time.time() < end_time and not self.stop_event.is_set():
            time.sleep(min(0.1, end_time - time.time()))
