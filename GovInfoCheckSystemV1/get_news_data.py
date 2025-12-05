import requests
import re
import json
import logging
import time

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    # 设置请求头
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-encoding': 'gzip, deflate, br, zstd',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'cache-control': 'max-age=0',
        'connection': 'keep-alive',
        'host': 'so.ifeng.com',
        'sec-ch-ua': '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'none',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0'
    }
    
    # 定义关键词
    keyword = "科技"
    
    try:
        # 访问搜索页面
        url = f"https://so.ifeng.com/?q={keyword}&c=1"
        logging.info(f"访问URL: {url}")
        
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        logging.info(f"状态码: {response.status_code}")
        logging.info(f"内容长度: {len(response.text)} 字符")
        
        # 保存完整的HTML
        with open('full_so_ifeng.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        logging.info("完整HTML已保存到 full_so_ifeng.html")
        
        # 尝试提取所有可能包含新闻数据的JavaScript变量
        logging.info("\n=== 提取JavaScript变量 ===")
        
        # 查找所有可能的数据变量
        patterns = [
            r'var\s+([a-zA-Z0-9_]+)\s*=\s*({.*?});',  # var data = {...}
            r'window\.([a-zA-Z0-9_]+)\s*=\s*({.*?});',  # window.data = {...}
            r'let\s+([a-zA-Z0-9_]+)\s*=\s*({.*?});',  # let data = {...}
            r'const\s+([a-zA-Z0-9_]+)\s*=\s*({.*?});',  # const data = {...}
            r'\.([a-zA-Z0-9_]+)\s*=\s*({.*?});',  # .data = {...}
            r'var\s+([a-zA-Z0-9_]+)\s*=\s*\[(.*?)\];',  # var data = [...] 
            r'window\.([a-zA-Z0-9_]+)\s*=\s*\[(.*?)\];',  # window.data = [...] 
            r'let\s+([a-zA-Z0-9_]+)\s*=\s*\[(.*?)\];',  # let data = [...] 
            r'const\s+([a-zA-Z0-9_]+)\s*=\s*\[(.*?)\];'  # const data = [...] 
        ]
        
        found_variables = []
        for pattern in patterns:
            matches = re.findall(pattern, response.text, re.DOTALL)
            for match in matches:
                if len(match) == 2:
                    var_name, var_value = match
                    try:
                        # 尝试解析为JSON
                        if var_value.startswith('{'):
                            json_data = json.loads(var_value)
                            if isinstance(json_data, dict):
                                found_variables.append((var_name, 'object', list(json_data.keys())))
                        elif var_value.startswith('['):
                            json_data = json.loads(var_value)
                            if isinstance(json_data, list):
                                found_variables.append((var_name, 'array', len(json_data)))
                    except json.JSONDecodeError:
                        continue
        
        # 输出找到的变量
        if found_variables:
            logging.info(f"找到 {len(found_variables)} 个可能包含数据的变量:")
            for var_name, var_type, info in found_variables:
                logging.info(f"- {var_name}: {var_type} {info}")
        else:
            logging.info("未找到明显的数据变量")
        
        # 查找所有可能的API调用
        logging.info("\n=== 查找API调用 ===")
        api_patterns = [
            r'fetch\(["\'](.*?)["\']',
            r'\.get\(["\'](.*?)["\']',
            r'\.post\(["\'](.*?)["\']',
            r'axios\.get\(["\'](.*?)["\']',
            r'axios\.post\(["\'](.*?)["\']',
            r'XHR\.open\(["\']GET["\'],\s*["\'](.*?)["\']',
            r'XHR\.open\(["\']POST["\'],\s*["\'](.*?)["\']'
        ]
        
        found_apis = set()
        for pattern in api_patterns:
            matches = re.findall(pattern, response.text)
            for match in matches:
                if match:
                    found_apis.add(match)
        
        if found_apis:
            logging.info(f"找到 {len(found_apis)} 个可能的API调用:")
            for api_url in sorted(found_apis):
                logging.info(f"- {api_url}")
        else:
            logging.info("未找到明显的API调用")
        
        # 查找iframe
        logging.info("\n=== 查找iframe ===")
        iframe_pattern = r'<iframe[^>]*src=["\'](.*?)["\'][^>]*>'
        iframes = re.findall(iframe_pattern, response.text)
        if iframes:
            logging.info(f"找到 {len(iframes)} 个iframe:")
            for iframe_url in iframes[:5]:  # 只显示前5个
                logging.info(f"- {iframe_url}")
        else:
            logging.info("未找到iframe")
        
        # 尝试直接提取新闻数据（通过HTML结构）
        logging.info("\n=== 尝试直接提取新闻数据 ===")
        
        # 查找可能的新闻标题
        title_patterns = [
            r'<h[1-6][^>]*>(.*?)</h[1-6]>',
            r'<a[^>]*title=["\'](.*?)["\'][^>]*>',
            r'<div[^>]*class=["\'].*?title.*?["\'][^>]*>(.*?)</div>'
        ]
        
        found_titles = set()
        for pattern in title_patterns:
            matches = re.findall(pattern, response.text, re.DOTALL)
            for match in matches:
                # 清理标题
                clean_title = re.sub(r'<.*?>', '', match).strip()
                if clean_title and len(clean_title) > 5:
                    found_titles.add(clean_title)
        
        if found_titles:
            logging.info(f"找到 {len(found_titles)} 个可能的新闻标题:")
            for title in sorted(found_titles)[:10]:  # 只显示前10个
                logging.info(f"- {title}")
        else:
            logging.info("未找到明显的新闻标题")
        
    except Exception as e:
        logging.error(f"执行失败: {str(e)}")

if __name__ == "__main__":
    main()
