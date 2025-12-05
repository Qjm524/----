import requests
import re
import logging
import time
import random
import json

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/simple_crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SimplePhoenixCrawler:
    """简化版凤凰网新闻搜索爬虫"""
    
    def __init__(self):
        self.base_url = "https://so.ifeng.com/?q={}&c=1"
        self.headers = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "cache-control": "max-age=0",
            "connection": "keep-alive",
            "host": "so.ifeng.com",
            "sec-ch-ua": '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": "Windows",
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "same-site",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0"
        }
        # 添加会话管理，保持cookie
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def crawl(self, keyword, max_retries=3):
        """执行爬取任务
        
        Args:
            keyword: 搜索关键字
            max_retries: 最大重试次数
            
        Returns:
            list: 包含新闻数据的列表
        """
        logger.info(f"开始爬取关键词: {keyword}")
        
        url = self.base_url.format(requests.utils.quote(keyword))
        
        for retry in range(max_retries):
            try:
                # 随机延迟，避免被封
                time.sleep(random.uniform(1, 3))
                
                response = self.session.get(url, timeout=10)
                response.raise_for_status()  # 检查请求是否成功
                
                logger.info(f"成功获取响应: {url}")
                
                # 保存HTML响应到文件，用于调试
                with open('simple_debug_response.html', 'w', encoding='utf-8') as f:
                    f.write(response.text)
                logger.info("HTML响应已保存到simple_debug_response.html文件")
                
                # 解析HTML内容
                news_list = self.parse_html(response.text)
                logger.info(f"解析完成，共获取 {len(news_list)} 条新闻")
                
                return news_list
                
            except requests.RequestException as e:
                logger.error(f"请求失败 (重试 {retry+1}/{max_retries}): {str(e)}")
                if retry < max_retries - 1:
                    continue
                else:
                    logger.error(f"最大重试次数已达，爬取失败: {str(e)}")
                    raise
    
    def parse_html(self, html_content):
        """解析HTML内容，提取新闻数据
        
        Args:
            html_content: HTML内容字符串
            
        Returns:
            list: 包含新闻数据的列表
        """
        news_list = []
        
        # 1. 首先尝试提取所有可能的JavaScript变量
        logger.info("尝试提取所有JavaScript变量...")
        
        # 查找所有包含数据的JavaScript变量
        data_vars = re.findall(r'var\s+(\w+)\s*=\s*({.*?});', html_content, re.DOTALL)
        for var_name, var_content in data_vars:
            logger.info(f"找到变量: {var_name}")
            try:
                data = json.loads(var_content)
                logger.info(f"变量 {var_name} 包含键: {list(data.keys())}")
                
                # 检查是否包含新闻数据
                if any(key in data for key in ['slideContent', 'hourRank', 'todayRank', 'newsList', 'searchData', 'data']):
                    logger.info(f"变量 {var_name} 可能包含新闻数据")
                    news_list.extend(self.extract_news_from_data(data))
            except json.JSONDecodeError as e:
                logger.error(f"解析变量 {var_name} 失败: {e}")
                continue
        
        # 2. 尝试直接查找新闻HTML结构
        logger.info("\n尝试直接查找新闻HTML结构...")
        
        # 查找可能的新闻列表容器
        list_patterns = [
            r'<div[^>]*class=["\']searchList["\'][^>]*>(.*?)</div>',
            r'<ul[^>]*class=["\']newsList["\'][^>]*>(.*?)</ul>',
            r'<div[^>]*id=["\']newsList["\'][^>]*>(.*?)</div>'
        ]
        
        for pattern in list_patterns:
            matches = re.findall(pattern, html_content, re.DOTALL)
            if matches:
                logger.info(f"找到匹配的列表容器，使用模式: {pattern[:50]}...")
                for match in matches:
                    # 提取新闻项
                    news_items = re.findall(r'<li[^>]*class=["\']searchList-item["\'][^>]*>(.*?)</li>', match, re.DOTALL)
                    logger.info(f"找到 {len(news_items)} 个新闻项")
                    
                    for item in news_items:
                        news_data = self.extract_news_from_item(item)
                        if news_data:
                            news_list.append(news_data)
                break
        
        # 3. 尝试查找其他可能的新闻模式
        logger.info("\n尝试查找其他可能的新闻模式...")
        
        # 查找标题模式
        title_pattern = r'<h3[^>]*class=["\'](.*?)title["\'][^>]*>.*?<a[^>]*href=["\'](.*?)["\'][^>]*>(.*?)</a>.*?</h3>'
        titles = re.findall(title_pattern, html_content, re.DOTALL)
        logger.info(f"找到 {len(titles)} 个标题")
        
        return news_list
    
    def extract_news_from_data(self, data):
        """从JSON数据中提取新闻"""
        news_list = []
        
        # 处理不同类型的数据结构
        if 'slideContent' in data:
            for item in data['slideContent']:
                if item.get('type') == 'web':
                    news_data = {
                        'title': item.get('title', ''),
                        'summary': item.get('summary', ''),
                        'cover': item.get('thumbnail', '') or (item.get('thumbnails', {}).get('image', [{}])[0].get('url', '') if item.get('thumbnails') else ''),
                        'url': item.get('url', ''),
                        'source': item.get('source', '')
                    }
                    news_list.append(news_data)
        
        if 'hourRank' in data:
            for item in data['hourRank']:
                news_data = {
                    'title': item.get('title', ''),
                    'summary': '',
                    'cover': '',
                    'url': item.get('url', ''),
                    'source': ''
                }
                news_list.append(news_data)
        
        if 'todayRank' in data:
            for item in data['todayRank']:
                news_data = {
                    'title': item.get('title', ''),
                    'summary': '',
                    'cover': item.get('img', ''),
                    'url': item.get('url', ''),
                    'source': ''
                }
                news_list.append(news_data)
        
        if 'newsList' in data and isinstance(data['newsList'], list):
            for item in data['newsList']:
                news_data = {
                    'title': item.get('title', ''),
                    'summary': item.get('summary', ''),
                    'cover': item.get('cover', ''),
                    'url': item.get('url', ''),
                    'source': item.get('source', '')
                }
                news_list.append(news_data)
        
        return news_list
    
    def extract_news_from_item(self, item_html):
        """从单个新闻HTML项中提取新闻数据"""
        # 提取标题和URL
        title_match = re.search(r'<a[^>]*href=["\'](.*?)["\'][^>]*>(.*?)</a>', item_html, re.DOTALL)
        if not title_match:
            return None
        
        url = title_match.group(1)
        title = re.sub(r'<[^>]*>', '', title_match.group(2)).strip()
        
        # 提取摘要
        summary_match = re.search(r'<p[^>]*class=["\'](.*?)summary["\'][^>]*>(.*?)</p>', item_html, re.DOTALL)
        summary = ''
        if summary_match:
            summary = re.sub(r'<[^>]*>', '', summary_match.group(2)).strip()
        
        # 提取来源
        source_match = re.search(r'<span[^>]*class=["\'](.*?)source["\'][^>]*>(.*?)</span>', item_html, re.DOTALL)
        source = ''
        if source_match:
            source = re.sub(r'<[^>]*>', '', source_match.group(2)).strip()
        
        # 提取封面图片
        cover_match = re.search(r'<img[^>]*src=["\'](.*?)["\'][^>]*>', item_html, re.DOTALL)
        cover = ''
        if cover_match:
            cover = cover_match.group(1).strip()
        
        return {
            'title': title,
            'summary': summary,
            'cover': cover,
            'url': url,
            'source': source
        }

# 如果直接运行此文件，进行测试
if __name__ == "__main__":
    crawler = SimplePhoenixCrawler()
    try:
        news = crawler.crawl("科技")
        logger.info(f"总共获取到 {len(news)} 条新闻")
        
        for i, item in enumerate(news[:5]):
            print(f"\n新闻 {i+1}:")
            print(f"标题: {item['title']}")
            print(f"摘要: {item['summary']}")
            print(f"封面: {item['cover']}")
            print(f"URL: {item['url']}")
            print(f"来源: {item['source']}")
    except Exception as e:
        logger.error(f"爬取失败: {str(e)}")
        print(f"爬取失败: {str(e)}")
