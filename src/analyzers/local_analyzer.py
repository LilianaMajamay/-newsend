"""
本地新闻分析模块
"""

from typing import Dict, List
from src.utils.logger import log


class LocalAnalyzer:
    """本地新闻分析器"""
    
    def analyze_news_impact_local(self, news_content: str, board_list: Dict[str, List[str]]) -> str:
        """本地快速分析新闻影响（备选方案）"""
        try:
            # 关键词匹配分析
            positive_keywords = ['上涨', '增长', '利好', '突破', '创新高', '大涨', '涨停', '获批', '成功', '增加', '提升', '改善']
            negative_keywords = ['下跌', '下降', '利空', '暴跌', '跌停', '风险', '危机', '失败', '减少', '恶化', '担忧']
            
            # 行业关键词匹配
            industry_matches = []
            for board in board_list.get('industry_boards', [])[:10]:
                if board in news_content:
                    industry_matches.append(board)
            
            # 概念关键词匹配
            concept_matches = []
            for board in board_list.get('concept_boards', [])[:10]:
                if board in news_content:
                    concept_matches.append(board)
            
            # 判断市场影响
            positive_count = sum(1 for kw in positive_keywords if kw in news_content)
            negative_count = sum(1 for kw in negative_keywords if kw in news_content)
            
            if positive_count > negative_count:
                market_impact = "利好"
            elif negative_count > positive_count:
                market_impact = "利空"
            else:
                market_impact = "中性"
            
            # 构建分析结果
            analysis = f"市场影响: {market_impact}"
            
            if industry_matches:
                analysis += f"\n相关行业: {', '.join(industry_matches[:3])}"
            
            if concept_matches:
                analysis += f"\n相关概念: {', '.join(concept_matches[:3])}"
            
            analysis += "\n(本地快速分析，详细分析请等待AI完成)"
            
            return analysis
            
        except Exception as e:
            return f"本地分析失败: {str(e)}"
    
    def extract_key_info(self, news_content: str) -> Dict[str, any]:
        """提取新闻关键信息"""
        import re
        
        key_info = {
            'companies': [],
            'numbers': [],
            'percentages': [],
            'dates': [],
            'locations': []
        }
        
        try:
            # 提取公司名称（简单匹配）
            company_patterns = [
                r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*(?:\s+(?:公司|集团|股份|有限公司)))',
                r'([\u4e00-\u9fa5]+(?:公司|集团|股份|有限公司))',
            ]
            for pattern in company_patterns:
                matches = re.findall(pattern, news_content)
                key_info['companies'].extend(matches)
            
            # 提取数字
            number_patterns = [
                r'(\d+(?:\.\d+)?)\s*(?:万亿|千亿|百亿|十亿|亿)',
                r'(\d+(?:\.\d+)?)\s*(?:万元|万)',
            ]
            for pattern in number_patterns:
                matches = re.findall(pattern, news_content)
                key_info['numbers'].extend(matches)
            
            # 提取百分比
            percentage_matches = re.findall(r'(\d+(?:\.\d+)?)\s*%', news_content)
            key_info['percentages'].extend(percentage_matches)
            
            # 提取日期
            date_patterns = [
                r'(\d{4}年\d{1,2}月\d{1,2}日)',
                r'(\d{1,2}月\d{1,2}日)',
                r'(今日|昨日|明日|今天|昨天|明天)',
            ]
            for pattern in date_patterns:
                matches = re.findall(pattern, news_content)
                key_info['dates'].extend(matches)
            
            # 提取地点
            location_patterns = [
                r'([\u4e00-\u9fa5]+(?:省|市|区|县))',
                r'(北京|上海|广州|深圳|杭州|南京|武汉|成都|重庆|天津)',
            ]
            for pattern in location_patterns:
                matches = re.findall(pattern, news_content)
                key_info['locations'].extend(matches)
            
            # 去重
            for key in key_info:
                key_info[key] = list(set(key_info[key]))
            
        except Exception as e:
            log(f"❌ 关键信息提取失败: {e}")
        
        return key_info
