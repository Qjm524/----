import asyncio
import json
import logging
import time
import random
from pyppeteer import launch
import requests

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/pyppeteer_crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PyppeteerPhoenixCrawler:
    """使用Pyppeteer的凤凰网新闻搜索爬虫"""
    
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
    
    async def crawl(self, keyword, max_retries=3):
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
                
                # 启动浏览器
                browser = await launch(
                    headless=True,  # 无头模式
                    args=[
                        '--no-sandbox',
                        '--disable-setuid-sandbox',
                        '--disable-dev-shm-usage',
                        '--disable-blink-features=AutomationControlled',
                        f'--user-agent={self.headers["user-agent"]}'
                    ],
                    ignoreHTTPSErrors=True,
                    defaultViewport={'width': 1920, 'height': 1080}
                )
                
                # 创建新页面
                page = await browser.newPage()
                
                # 设置请求头
                await page.setExtraHTTPHeaders({
                    'Accept-Language': self.headers['accept-language'],
                    'Referer': 'https://www.ifeng.com/'
                })
                
                # 拦截网络请求，捕获API响应
                api_responses = []
                
                async def intercept_response(response):
                    """拦截网络响应，捕获API数据"""
                    try:
                        url = response.url
                        if ('api' in url or 'json' in url) and (response.status == 200 or response.status == 304):
                            content_type = response.headers.get('content-type', '')
                            if 'json' in content_type.lower():
                                # 获取JSON响应内容
                                json_data = await response.json()
                                logger.info(f"捕获API响应: {url}")
                                api_responses.append({
                                    'url': url,
                                    'status': response.status,
                                    'headers': dict(response.headers),
                                    'data': json_data
                                })
                    except Exception as e:
                        logger.error(f"拦截响应时出错: {str(e)}")
                    return response
                
                # 设置响应拦截
                page.on('response', intercept_response)
                
                # 访问页面
                logger.info(f"正在访问: {url}")
                await page.goto(url, waitUntil='networkidle0', timeout=30000)
                
                # 等待搜索结果加载
                logger.info("等待搜索结果加载...")
                await page.waitForSelector('.searchList', {'timeout': 10000})  # 等待搜索结果列表
                
                # 等待额外时间确保所有数据加载完成
                await asyncio.sleep(3)
                
                # 保存当前页面HTML，用于调试
                html_content = await page.content()
                with open('pyppeteer_debug_response.html', 'w', encoding='utf-8') as f:
                    f.write(html_content)
                logger.info("HTML响应已保存到pyppeteer_debug_response.html文件")
                
                # 尝试执行JavaScript获取页面数据
                logger.info("尝试执行JavaScript获取页面数据...")
                
                # 获取搜索结果列表元素
                search_items = await page.querySelectorAll('.searchList-item')
                logger.info(f"找到 {len(search_items)} 个搜索结果项")
                
                # 提取每个搜索结果项的数据
                news_list = []
                for item in search_items:
                    try:
                        # 提取标题和URL
                        title_element = await item.querySelector('.searchList-item-title a')
                        title = await page.evaluate('(element) => element.textContent', title_element)
                        url = await page.evaluate('(element) => element.href', title_element)
                        
                        # 提取摘要
                        summary_element = await item.querySelector('.searchList-item-summary')
                        summary = await page.evaluate('(element) => element.textContent', summary_element) if summary_element else ''
                        
                        # 提取来源
                        source_element = await item.querySelector('.searchList-item-source')
                        source = await page.evaluate('(element) => element.textContent', source_element) if source_element else ''
                        
                        # 提取封面图片
                        cover_element = await item.querySelector('.searchList-item-pic img')
                        cover = await page.evaluate('(element) => element.src', cover_element) if cover_element else ''
                        
                        # 添加到新闻列表
                        news_data = {
                            'title': title.strip(),
                            'summary': summary.strip(),
                            'cover': cover.strip(),
                            'url': url.strip(),
                            'source': source.strip()
                        }
                        news_list.append(news_data)
                        
                    except Exception as e:
                        logger.error(f"提取新闻项数据时出错: {str(e)}")
                        continue
                
                # 关闭浏览器
                await browser.close()
                
                logger.info(f"解析完成，共获取 {len(news_list)} 条新闻")
                
                return news_list
                
            except Exception as e:
                logger.error(f"爬取失败 (重试 {retry+1}/{max_retries}): {str(e)}")
                if retry < max_retries - 1:
                    continue
                else:
                    logger.error(f"最大重试次数已达，爬取失败: {str(e)}")
                    raise

# 如果直接运行此文件，进行测试
if __name__ == "__main__":
    crawler = PyppeteerPhoenixCrawler()
    try:
        # 运行异步爬虫
        news = asyncio.run(crawler.crawl("科技"))
        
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
