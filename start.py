#!/usr/bin/env python3
"""
新闻推送系统启动脚本
"""

import sys
import argparse
from main import NewsSystem
from src.utils.logger import log


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='新闻推送系统')
    parser.add_argument('--test', action='store_true', help='运行系统测试')
    parser.add_argument('--config', action='store_true', help='显示配置信息')
    
    args = parser.parse_args()
    
    if args.test:
        # 运行测试
        import test_system
        test_system.main()
        return
    
    if args.config:
        # 显示配置信息
        import config
        log("📊 系统配置信息:")
        log(f"├─ WxPusher Token: {config.WXPUSHER_TOKEN[:10]}...")
        log(f"├─ DeepSeek API Key: {config.DEEPSEEK_API_KEY[:10]}...")
        log(f"├─ AI模型: {config.AI_MODEL}")
        log(f"├─ 数据库主机: {config.DB_HOST}")
        log(f"├─ 数据库名称: {config.DB_NAME}")
        log(f"├─ AI分析线程数: {config.AI_ANALYSIS_THREADS}")
        log(f"├─ 即时推送阈值: {config.INSTANT_PUSH_THRESHOLD}星")
        log(f"├─ 定时推送阈值: {config.SCHEDULED_PUSH_THRESHOLD}星")
        log(f"└─ 推送冷却时间: {config.INSTANT_PUSH_COOLDOWN}秒")
        return
    
    # 启动系统
    try:
        system = NewsSystem()
        system.start()
    except KeyboardInterrupt:
        log("\n👋 用户中断，系统已退出")
    except Exception as e:
        log(f"❌ 系统启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
