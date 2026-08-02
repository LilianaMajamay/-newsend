"""
测试新浪财经7x24新闻爬取
"""

from src.crawlers import NewsCrawler
import json


def test_sina_7x24():
    """测试新浪财经7x24新闻爬取"""
    print("🧪 测试新浪财经7x24新闻爬取...")
    
    try:
        crawler = NewsCrawler()
        
        # 测试网络连接
        if not crawler.test_connection():
            print("❌ 网络连接失败")
            return False
        
        print("✅ 网络连接正常")
        
        # 测试爬取7x24新闻
        print("🔄 开始爬取新浪财经7x24新闻...")
        news_list = crawler._crawl_sina_7x24_news(30)  # 爬取最近30分钟的新闻
        
        if news_list:
            print(f"✅ 爬取成功: {len(news_list)} 条新闻")
            
            # 显示前3条新闻详情
            for i, news in enumerate(news_list[:3], 1):
                print(f"\n📰 新闻 {i}:")
                print(f"  ID: {news.get('id', 'N/A')}")
                print(f"  标题: {news.get('title', 'N/A')}")
                print(f"  时间: {news.get('time', 'N/A')}")
                print(f"  来源: {news.get('source', 'N/A')}")
                print(f"  内容: {news.get('content', 'N/A')[:200]}...")
                print(f"  链接: {news.get('url', 'N/A')}")
            
            return True
        else:
            print("⚠️ 未获取到新闻")
            
            # 测试备用方法
            print("🔄 尝试备用爬取方法...")
            backup_news = crawler._crawl_sina_7x24_backup(30)
            
            if backup_news:
                print(f"✅ 备用方法爬取成功: {len(backup_news)} 条新闻")
                
                # 显示第一条新闻
                if backup_news:
                    news = backup_news[0]
                    print(f"\n📰 备用方法获取的新闻:")
                    print(f"  标题: {news.get('title', 'N/A')}")
                    print(f"  时间: {news.get('time', 'N/A')}")
                    print(f"  内容: {news.get('content', 'N/A')[:200]}...")
                
                return True
            else:
                print("❌ 备用方法也未获取到新闻")
                return False
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False


def test_all_sources():
    """测试所有新闻源"""
    print("\n🧪 测试所有新闻源...")
    
    try:
        crawler = NewsCrawler()
        
        # 测试完整的爬取流程
        print("🔄 开始完整爬取测试...")
        all_news = crawler.crawl_recent_news(60)  # 爬取最近60分钟的新闻
        
        if all_news:
            print(f"✅ 完整爬取成功: {len(all_news)} 条新闻")
            
            # 按来源统计
            source_stats = {}
            for news in all_news:
                source = news.get('source', '未知')
                source_stats[source] = source_stats.get(source, 0) + 1
            
            print("📊 新闻来源统计:")
            for source, count in source_stats.items():
                print(f"  {source}: {count} 条")
            
            # 显示最新的3条新闻
            print("\n📰 最新新闻:")
            for i, news in enumerate(all_news[:3], 1):
                print(f"  {i}. [{news.get('source', 'N/A')}] {news.get('title', 'N/A')}")
                print(f"     时间: {news.get('time', 'N/A')}")
            
            return True
        else:
            print("⚠️ 未获取到任何新闻")
            return False
            
    except Exception as e:
        print(f"❌ 完整测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("🚀 开始新浪财经7x24新闻爬取测试...")
    print("=" * 60)
    
    results = []
    
    # 测试新浪7x24
    results.append(("新浪财经7x24", test_sina_7x24()))
    
    # 测试所有新闻源
    results.append(("所有新闻源", test_all_sources()))
    
    # 显示测试结果
    print("\n" + "=" * 60)
    print("📊 测试结果汇总:")
    
    passed = 0
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"├─ {name}: {status}")
        if result:
            passed += 1
    
    print(f"└─ 总计: {passed}/{len(results)} 项测试通过")
    
    if passed == len(results):
        print("\n🎉 所有测试通过！新浪财经7x24爬虫工作正常")
    else:
        print(f"\n⚠️ 有 {len(results) - passed} 项测试失败")


if __name__ == "__main__":
    main()