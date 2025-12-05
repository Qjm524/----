import requests
import re
import json
import logging
from urllib.parse import urlparse, urljoin

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_scripts_from_html(html_content, base_url="https://so.ifeng.com/"):
    """从HTML中提取所有脚本URL"""
    script_pattern = r'<script[^>]*src=["\'](.*?)["\'][^>]*>'
    scripts = re.findall(script_pattern, html_content)
    
    # 处理相对URL
    absolute_scripts = []
    for script in scripts:
        if script.startswith('http'):
            absolute_scripts.append(script)
        else:
            absolute_scripts.append(urljoin(base_url, script))
    
    return absolute_scripts

def download_script(url, headers):
    """下载脚本内容"""
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.text
    except Exception as e:
        logging.error(f"下载脚本失败 {url}: {str(e)}")
        return None

def find_api_patterns(script_content):
    """在脚本中查找API模式"""
    patterns = {
        'fetch_urls': re.findall(r'fetch\(["\'](.*?)["\']', script_content),
        'ajax_urls': re.findall(r'\.ajax\([^)]*url:["\'](.*?)["\']', script_content),
        'get_urls': re.findall(r'\.get\(["\'](.*?)["\']', script_content),
        'post_urls': re.findall(r'\.post\(["\'](.*?)["\']', script_content),
        'axios_urls': re.findall(r'axios\.(get|post)\(["\'](.*?)["\']', script_content),
        'api_strings': re.findall(r'["\'](https?://[^"\']*api[^"\']*)["\']', script_content),
        'json_strings': re.findall(r'["\'](https?://[^"\']*\.json[^"\']*)["\']', script_content)
    }
    
    return patterns

def test_api_endpoints(api_urls, headers, keyword):
    """测试找到的API端点"""
    logging.info(f"\n=== 测试API端点 (共{len(api_urls)}个) ===")
    
    for i, url in enumerate(api_urls[:20]):  # 只测试前20个
        try:
            # 替换URL中的占位符
            test_url = url.replace('{keyword}', keyword)
            test_url = test_url.replace(':keyword', keyword)
            test_url = test_url.replace('keyword', keyword)
            
            logging.info(f"测试 {i+1}/{len(api_urls)}: {test_url}")
            
            response = requests.get(test_url, headers=headers)
            response.raise_for_status()
            
            logging.info(f"  状态码: {response.status_code}")
            logging.info(f"  内容长度: {len(response.text)} 字符")
            
            # 检查是否是JSON
            if 'application/json' in response.headers.get('content-type', ''):
                try:
                    json_data = response.json()
                    logging.info(f"  JSON格式: 是")
                    logging.info(f"  结构: {type(json_data).__name__}")
                    
                    if isinstance(json_data, dict):
                        keys = list(json_data.keys())
                        logging.info(f"  键: {keys[:10]}...")
                        
                        # 检查是否包含新闻相关数据
                        for key in ['data', 'news', 'items', 'result', 'results', 'list', 'content']:
                            if key in json_data:
                                value = json_data[key]
                                logging.info(f"  {key}: {type(value).__name__} ({len(value) if isinstance(value, (list, dict)) else 'N/A'})")
                                
                                # 如果找到可能的新闻数据，保存下来
                                if isinstance(value, (list, dict)) and len(str(value)) > 100:
                                    with open(f'api_response_{i}.json', 'w', encoding='utf-8') as f:
                                        json.dump(json_data, f, ensure_ascii=False, indent=2)
                                    logging.info(f"  数据已保存到 api_response_{i}.json")
                                    break
                    elif isinstance(json_data, list):
                        logging.info(f"  数组长度: {len(json_data)}")
                        if len(json_data) > 0:
                            first_item = json_data[0]
                            if isinstance(first_item, dict):
                                logging.info(f"  第一个元素键: {list(first_item.keys())[:10]}...")
                
                except json.JSONDecodeError:
                    logging.info(f"  JSON格式: 否")
            else:
                logging.info(f"  内容类型: {response.headers.get('content-type')}")
                
        except Exception as e:
            logging.error(f"  测试失败: {str(e)}")
        
        logging.info("  ---\n")

def main():
    # 设置请求头
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-encoding': 'gzip, deflate, br, zstd',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0'
    }
    
    keyword = "科技"
    
    try:
        # 第一步：获取搜索页面HTML
        search_url = f"https://so.ifeng.com/?q={keyword}&c=1"
        logging.info(f"访问搜索页面: {search_url}")
        
        response = requests.get(search_url, headers=headers)
        response.raise_for_status()
        
        # 第二步：提取所有脚本URL
        scripts = get_scripts_from_html(response.text)
        logging.info(f"找到 {len(scripts)} 个脚本")
        
        # 第三步：下载主要的脚本
        main_scripts = [s for s in scripts if 'pc_index' in s or 'so/' in s or 'search' in s]
        logging.info(f"主要脚本: {main_scripts}")
        
        all_api_patterns = []
        
        for script_url in main_scripts:
            logging.info(f"\n下载脚本: {script_url}")
            script_content = download_script(script_url, headers)
            
            if script_content:
                # 保存脚本内容用于分析
                script_name = script_url.split('/')[-1]
                with open(f'script_{script_name}.js', 'w', encoding='utf-8') as f:
                    f.write(script_content)
                logging.info(f"脚本已保存到 script_{script_name}.js")
                
                # 查找API模式
                patterns = find_api_patterns(script_content)
                
                # 收集所有API URL
                for pattern_type, urls in patterns.items():
                    for url in urls:
                        if isinstance(url, tuple):
                            all_api_patterns.append(url[1])
                        else:
                            all_api_patterns.append(url)
        
        # 去重
        unique_apis = list(set(all_api_patterns))
        logging.info(f"\n找到 {len(unique_apis)} 个可能的API URL")
        
        if unique_apis:
            logging.info("API URL列表:")
            for api in unique_apis:
                logging.info(f"- {api}")
            
            # 测试API端点
            test_api_endpoints(unique_apis, headers, keyword)
        
        # 第四步：尝试常见的API模式
        logging.info("\n=== 尝试常见的API模式 ===")
        common_patterns = [
            f"https://so.ifeng.com/api/search?q={keyword}&c=1",
            f"https://so.ifeng.com/search/api?q={keyword}&c=1",
            f"https://api.ifeng.com/so/search?q={keyword}&c=1",
            f"https://so.ifeng.com/api/v1/search?q={keyword}&c=1",
            f"https://so.ifeng.com/getData?q={keyword}&c=1",
            f"https://so.ifeng.com/query?q={keyword}&c=1",
            f"https://so.ifeng.com/service/search?q={keyword}&c=1"
        ]
        
        test_api_endpoints(common_patterns, headers, keyword)
        
    except Exception as e:
        logging.error(f"执行失败: {str(e)}")

if __name__ == "__main__":
    main()
