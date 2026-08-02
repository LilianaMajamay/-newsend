"""
系统功能测试脚本
"""

import time

from src.core import classify_news, evaluate_news_importance
from src.crawlers import NewsCrawler


def test_crawler():
    """测试新闻爬虫"""
    print("🧪 测试新闻爬虫...")
    
    try:
        crawler = NewsCrawler()
        
        # 测试网络连接
        if not crawler.test_connection():
            print("❌ 网络连接失败")
            return False
        
        print("✅ 网络连接正常")
        
        # 测试爬取新闻
        print("🔄 开始爬取测试...")
        news_list = crawler.crawl_recent_news_for_instant()
        
        if news_list:
            print(f"✅ 爬取成功: {len(news_list)} 条新闻")
            
            # 显示前3条新闻
            for i, news in enumerate(news_list[:3], 1):
                title = news.get('title', '无标题')[:50]
                source = news.get('source', '未知来源')
                print(f"  {i}. [{source}] {title}...")
            
            return True
        else:
            print("⚠️ 未获取到新闻（可能是时间段内无新闻）")
            return True  # 这也是正常情况
            
    except Exception as e:
        print(f"❌ 爬虫测试失败: {e}")
        return False


def test_news_processing():
    """测试新闻处理"""
    print("\n🧪 测试新闻处理...")
    
    try:
        # 测试新闻数据
        test_news = {
            'id': 'test_001',
            'title': '央行宣布降准0.5个百分点',
            'content': '央行宣布降准0.5个百分点，释放流动性约1万亿元，股市大涨，银行板块领涨',
            'time': '2024-01-01 12:00:00',
            'source': '测试',
            'timestamp': time.time()
        }
        
        # 测试分类
        category = classify_news(test_news['content'])
        print(f"✅ 新闻分类: {category}")
        
        # 测试重要性评估
        importance = evaluate_news_importance(test_news['content'], category)
        print(f"✅ 重要性评估: {importance}星")
        
        return True
        
    except Exception as e:
        print(f"❌ 新闻处理测试失败: {e}")
        return False


def test_database():
    """测试数据库连接"""
    print("\n🧪 测试数据库连接...")
    
    try:
        from src.database import DatabaseManager
        
        db_manager = DatabaseManager()
        connection = db_manager.get_connection()
        
        if connection:
            print("✅ 数据库连接成功")
            
            # 测试获取板块数据
            board_list = db_manager.get_board_list()
            industry_count = len(board_list.get('industry_boards', []))
            concept_count = len(board_list.get('concept_boards', []))
            
            print(f"✅ 板块数据获取: 行业{industry_count}个, 概念{concept_count}个")
            
            db_manager.close_connection()
            return True
        else:
            print("❌ 数据库连接失败")
            return False
            
    except Exception as e:
        print(f"❌ 数据库测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("🚀 开始系统功能测试...")
    print("=" * 50)
    
    results = []
    
    # 测试各个组件
    results.append(("新闻爬虫", test_crawler()))
    results.append(("新闻处理", test_news_processing()))
    results.append(("数据库连接", test_database()))
    
    # 显示测试结果
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    
    passed = 0
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"├─ {name}: {status}")
        if result:
            passed += 1
    
    print(f"└─ 总计: {passed}/{len(results)} 项测试通过")
    
    if passed == len(results):
        print("\n🎉 所有测试通过！系统可以正常启动")
        print("\n💡 启动命令: python main.py")
    else:
        print(f"\n⚠️ 有 {len(results) - passed} 项测试失败，请检查配置")
        print("💡 常见问题:")
        print("  - 检查网络连接")
        print("  - 检查数据库配置")
        print("  - 检查API密钥配置")


if __name__ == "__main__":
    main()