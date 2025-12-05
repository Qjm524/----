import requests
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PhoenixAPITester:
    def __init__(self):
        self.base_url = "https://api.ifeng.com/so/search"
        self.headers = {
            "accept": "application/json, text/plain, */*",
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "cache-control": "no-cache",
            "connection": "keep-alive",
            "host": "api.ifeng.com",
            "pragma": "no-cache",
            "sec-ch-ua": '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": "Windows",
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def test_api(self, keyword):
        """测试凤凰网搜索API"""
        params = {
            "q": keyword,
            "c": "1",
            "page": "1",
            "size": "10"
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            logger.info(f"API请求成功，状态码: {response.status_code}")
            logger.info(f"响应内容类型: {response.headers.get('content-type')}")
            
            # 保存响应内容
            with open('api_response.json', 'w', encoding='utf-8') as f:
                f.write(response.text)
            logger.info("API响应已保存到api_response.json")
            
            # 尝试解析JSON
            try:
                data = response.json()
                logger.info(f"成功解析JSON，结构: {list(data.keys())}")
                
                # 分析新闻数据
                if 'data' in data:
                    if isinstance(data['data'], list):
                        logger.info(f"data字段包含 {len(data['data'])} 条新闻")
                        for i, item in enumerate(data['data'][:3]):
                            logger.info(f"第 {i+1} 条新闻: {item}")
                    else:
                        logger.info(f"data字段结构: {list(data['data'].keys())}")
            except json.JSONDecodeError as e:
                logger.error(f"解析JSON失败: {e}")
                logger.info(f"响应内容长度: {len(response.text)}")
                logger.info(f"响应内容前1000字符: {response.text[:1000]}")
        
        except requests.RequestException as e:
            logger.error(f"API请求失败: {e}")
    
    def test_multiple_apis(self, keyword):
        """测试多个可能的API端点"""
        api_endpoints = [
            "https://api.ifeng.com/so/search",
            "https://so.ifeng.com/api/search",
            "https://so.ifeng.com/search/api",
            "https://so.ifeng.com/api/v1/search",
            "https://so.ifeng.com/api/v2/search"
        ]
        
        for endpoint in api_endpoints:
            logger.info(f"\n测试API端点: {endpoint}")
            try:
                response = self.session.get(endpoint, params={"q": keyword, "c": "1"}, timeout=10)
                logger.info(f"状态码: {response.status_code}, 内容类型: {response.headers.get('content-type')}")
                
                # 保存前2000字符
                with open(f'api_response_{endpoint.split("/")[-2]}_{endpoint.split("/")[-1]}.json', 'w', encoding='utf-8') as f:
                    f.write(response.text[:2000])
            except Exception as e:
                logger.error(f"请求失败: {e}")

if __name__ == "__main__":
    tester = PhoenixAPITester()
    tester.test_multiple_apis("科技")
