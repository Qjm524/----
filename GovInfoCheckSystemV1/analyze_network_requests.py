import requests
import json
from urllib.parse import urlparse, parse_qs

# 确保logs目录存在
import os
os.makedirs('logs', exist_ok=True)

def analyze_network_requests(keyword):
    """分析凤凰网搜索的网络请求，寻找API接口"""
    search_url = f"https://so.ifeng.com/?q={requests.utils.quote(keyword)}&c=1"
    
    headers = {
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
    
    session = requests.Session()
    session.headers.update(headers)
    
    try:
        # 获取初始页面
        response = session.get(search_url, timeout=10)
        response.raise_for_status()
        
        # 查找可能的数据请求URL
        print("正在分析页面中的JavaScript...")
        
        # 尝试找到API请求的URL模式
        # 常见的新闻API模式
        api_patterns = [
            'api.ifeng.com',
            'if.api.ifeng.com',
            'so.ifeng.com/api',
            'ifeng.com/api',
            'search.ifeng.com'
        ]
        
        # 检查页面中是否有API URL
        found_apis = []
        for pattern in api_patterns:
            if pattern in response.text:
                found_apis.append(pattern)
                print(f"找到API模式: {pattern}")
        
        if found_apis:
            print("\n找到的API模式:", found_apis)
        else:
            print("\n未找到明显的API模式，尝试直接搜索JSON数据...")
        
        # 尝试直接构造API请求
        # 根据常见的搜索API模式，凤凰网可能使用类似的结构
        test_api_urls = [
            f"https://so.ifeng.com/sofeng-search-app/search.do?q={requests.utils.quote(keyword)}&c=1",
            f"https://if.api.ifeng.com/search?q={requests.utils.quote(keyword)}&c=1",
            f"https://api.ifeng.com/search?q={requests.utils.quote(keyword)}&c=1",
            f"https://so.ifeng.com/api/search?q={requests.utils.quote(keyword)}&c=1"
        ]
        
        print("\n正在尝试测试API请求...")
        for url in test_api_urls:
            try:
                api_response = session.get(url, timeout=10)
                print(f"\n测试API: {url}")
                print(f"状态码: {api_response.status_code}")
                
                if api_response.status_code == 200:
                    # 尝试解析JSON
                    try:
                        json_data = api_response.json()
                        print(f"响应是JSON格式，长度: {len(json.dumps(json_data))}")
                        print(f"JSON结构: {list(json_data.keys())}")
                        
                        # 保存JSON响应到文件
                        with open(f'api_response_{keyword}.json', 'w', encoding='utf-8') as f:
                            json.dump(json_data, f, ensure_ascii=False, indent=2)
                        print(f"JSON响应已保存到: api_response_{keyword}.json")
                        
                    except json.JSONDecodeError:
                        print("响应不是JSON格式")
                        # 保存HTML响应到文件
                        with open(f'api_html_{keyword}.html', 'w', encoding='utf-8') as f:
                            f.write(api_response.text)
                        print(f"HTML响应已保存到: api_html_{keyword}.html")
                
            except Exception as e:
                print(f"请求失败: {str(e)}")
    
    except Exception as e:
        print(f"分析失败: {str(e)}")

if __name__ == "__main__":
    keyword = "科技"
    analyze_network_requests(keyword)