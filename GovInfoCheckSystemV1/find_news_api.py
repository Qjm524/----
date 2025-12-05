from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Chrome 配置
chrome_options = Options()
chrome_options.add_argument('--headless')  # 无头模式
chrome_options.add_argument('--disable-gpu')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')
chrome_options.add_argument('--window-size=1920,1080')

# 配置请求拦截器
class RequestInterceptor:
    def __init__(self):
        self.requests = []
        self.responses = []
    
    def capture_request(self, request):
        """捕获请求信息"""
        req_info = {
            'url': request.url,
            'method': request.method,
            'headers': dict(request.headers),
            'timestamp': time.time()
        }
        self.requests.append(req_info)
        logging.info(f"请求: {request.method} {request.url}")
        return request
    
    def capture_response(self, request, response):
        """捕获响应信息"""
        res_info = {
            'url': request.url,
            'status': response.status,
            'headers': dict(response.headers),
            'timestamp': time.time()
        }
        self.responses.append(res_info)
        logging.info(f"响应: {response.status} {request.url}")
        return response

def main():
    # 初始化Chrome驱动
    service = Service()
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    try:
        # 设置网络请求监听器
        driver.execute_cdp_cmd('Network.enable', {})
        
        # 捕获所有请求和响应
        all_requests = []
        all_responses = []
        
        def capture_request(request):
            all_requests.append(request)
            logging.info(f"请求: {request['method']} {request['url']}")
            
        def capture_response(response):
            all_responses.append(response)
            logging.info(f"响应: {response['response']['status']} {response['requestId']}")
        
        # 添加事件监听器
        driver.add_cdp_listener('Network.requestWillBeSent', capture_request)
        driver.add_cdp_listener('Network.responseReceived', capture_response)
        
        # 访问凤凰网搜索页面
        keyword = "科技"
        url = f"https://so.ifeng.com/?q={keyword}&c=1"
        logging.info(f"访问URL: {url}")
        driver.get(url)
        
        # 等待页面加载
        time.sleep(5)
        
        # 滚动页面，触发动态加载
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        
        # 保存所有请求信息
        request_ids = driver.execute_cdp_cmd('Network.getAllRequestIds', {})
        for request_id in request_ids['requestIds']:
            try:
                request = driver.execute_cdp_cmd('Network.getRequestDetails', {'requestId': request_id})
                all_requests.append(request)
                
                # 尝试获取响应内容
                try:
                    response = driver.execute_cdp_cmd('Network.getResponseBody', {'requestId': request_id})
                    if 'body' in response:
                        request['response_body'] = response['body']
                        
                        # 检查是否是JSON响应
                        if 'content-type' in request.get('responseHeaders', {}) and 'application/json' in request['responseHeaders']['content-type']:
                            try:
                                json_data = json.loads(response['body'])
                                request['response_json'] = json_data
                                logging.info(f"发现JSON响应: {request['url']}，包含键: {list(json_data.keys())}")
                            except json.JSONDecodeError:
                                pass
                except Exception as e:
                    logging.error(f"获取响应内容失败: {str(e)}")
                    
            except Exception as e:
                logging.error(f"获取请求详情失败: {str(e)}")
        
        # 保存请求信息到文件
        with open('network_requests.json', 'w', encoding='utf-8') as f:
            json.dump(all_requests, f, ensure_ascii=False, indent=2)
        
        logging.info(f"已保存 {len(all_requests)} 个请求信息到 network_requests.json")
        
        # 分析请求，找出可能的新闻API
        logging.info("\n=== 分析可能的新闻API ===")
        for request in all_requests:
            url = request.get('url', '')
            if any(keyword in url for keyword in ['api', 'data', 'search', 'news']):
                logging.info(f"可能的API: {url}")
                if 'response_json' in request:
                    logging.info(f"  响应包含: {json.dumps(list(request['response_json'].keys()), ensure_ascii=False)}")
        
    except Exception as e:
        logging.error(f"执行失败: {str(e)}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
