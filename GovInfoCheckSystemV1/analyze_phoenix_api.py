import requests
import re
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PhoenixAPIAnalyzer:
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
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def analyze(self, keyword):
        """分析凤凰网搜索页面，找出数据API"""
        url = self.base_url.format(requests.utils.quote(keyword))
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            logger.info(f"成功获取页面: {url}")
            
            # 保存完整HTML
            with open('phoenix_search.html', 'w', encoding='utf-8') as f:
                f.write(response.text)
            logger.info("页面已保存到phoenix_search.html")
            
            # 查找所有脚本标签
            scripts = re.findall(r'<script[^>]*>(.*?)</script>', response.text, re.DOTALL)
            logger.info(f"找到 {len(scripts)} 个脚本标签")
            
            # 分析每个脚本
            for i, script in enumerate(scripts):
                # 查找可能的API调用
                api_calls = re.findall(r'fetch\(["\'](.*?)["\']\)', script)
                if api_calls:
                    logger.info(f"脚本 {i+1} 中找到 fetch 调用: {api_calls}")
                
                # 查找可能的XHR请求
                xhr_calls = re.findall(r'XHR\.open\(["\'](.*?)["\'].*?["\'](.*?)["\']\)', script)
                if xhr_calls:
                    logger.info(f"脚本 {i+1} 中找到 XHR 请求: {xhr_calls}")
                
                # 查找包含搜索结果的数据
                search_data = re.findall(r'searchData\s*=\s*(.*?);', script, re.DOTALL)
                if search_data:
                    logger.info(f"脚本 {i+1} 中找到 searchData 变量")
                    self.analyze_search_data(search_data[0])
                
                # 查找可能的新闻数据
                news_data = re.findall(r'newsList\s*=\s*(.*?);', script, re.DOTALL)
                if news_data:
                    logger.info(f"脚本 {i+1} 中找到 newsList 变量")
                    self.analyze_news_data(news_data[0])
            
            # 查找所有JavaScript文件链接
            script_links = re.findall(r'<script[^>]*src=["\'](.*?)["\']', response.text)
            logger.info(f"找到 {len(script_links)} 个外部脚本链接")
            
            # 下载并分析外部脚本
            for link in script_links:
                if not link.startswith('http'):
                    link = f"https://so.ifeng.com{link}"
                
                try:
                    script_response = self.session.get(link, timeout=10)
                    script_response.raise_for_status()
                    
                    # 保存脚本
                    script_name = link.split('/')[-1]
                    with open(f'scripts/{script_name}', 'w', encoding='utf-8') as f:
                        f.write(script_response.text)
                    logger.info(f"已保存外部脚本: {script_name}")
                    
                    # 分析脚本内容
                    self.analyze_script_content(script_response.text, script_name)
                    
                except Exception as e:
                    logger.error(f"下载脚本 {link} 失败: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"分析失败: {e}")
    
    def analyze_script_content(self, script_content, script_name):
        """分析脚本内容，查找API调用"""
        # 查找API端点模式
        api_patterns = [
            r'/search/api',
            r'/api/search',
            r'/api/v1/search',
            r'/api/v2/search',
            r'/search/data',
            r'/search/result'
        ]
        
        for pattern in api_patterns:
            matches = re.findall(r'["\'](' + pattern + r'.*?)["\']', script_content)
            if matches:
                logger.info(f"在脚本 {script_name} 中找到 API 模式 {pattern}: {matches}")
    
    def analyze_search_data(self, data_str):
        """分析searchData变量"""
        try:
            data = json.loads(data_str)
            logger.info(f"成功解析 searchData，结构: {list(data.keys())}")
        except Exception as e:
            logger.error(f"解析 searchData 失败: {e}")
    
    def analyze_news_data(self, data_str):
        """分析newsList变量"""
        try:
            data = json.loads(data_str)
            if isinstance(data, list):
                logger.info(f"成功解析 newsList，包含 {len(data)} 条新闻")
                if len(data) > 0:
                    logger.info(f"第一条新闻结构: {list(data[0].keys())}")
            else:
                logger.info(f"成功解析 newsList，结构: {list(data.keys())}")
        except Exception as e:
            logger.error(f"解析 newsList 失败: {e}")

if __name__ == "__main__":
    analyzer = PhoenixAPIAnalyzer()
    analyzer.analyze("科技")
