import requests
from bs4 import BeautifulSoup
import json

# 应用URL
BASE_URL = 'http://127.0.0.1:5000'

# 测试搜索功能（包含CSRF令牌）
print("测试搜索功能...")

# 第一步：获取搜索页面，提取CSRF令牌
session = requests.Session()
response = session.get(f'{BASE_URL}/search')
if response.status_code != 200:
    print(f"获取搜索页面失败: {response.status_code}")
    exit()

# 解析HTML，提取CSRF令牌
soup = BeautifulSoup(response.text, 'html.parser')
csrf_token = soup.find('input', {'name': 'csrf_token'})['value']
print(f"获取到CSRF令牌: {csrf_token}")

# 第二步：发送POST请求，包含CSRF令牌
search_data = {
    'keyword': '科技',
    'csrf_token': csrf_token
}

response = session.post(f'{BASE_URL}/search', data=search_data)
print(f"POST请求状态码: {response.status_code}")

if response.status_code == 200:
    print("搜索功能测试成功！")
    print("响应内容长度:", len(response.text))
    
    # 检查响应是否包含预期内容
    if '搜索结果' in response.text and '科技' in response.text:
        print("搜索结果页面正确显示")
    else:
        print("搜索结果页面内容可能不正确")
else:
    print(f"搜索功能测试失败: {response.status_code}")
    print("响应内容:", response.text[:500] + "..." if len(response.text) > 500 else response.text)

# 检查是否还有Vite相关错误
soup = BeautifulSoup(response.text, 'html.parser')
vite_scripts = soup.find_all('script', src=lambda x: x and '@vite/client' in x)
if vite_scripts:
    print("警告: 页面中仍然包含Vite脚本引用")
else:
    print("成功: 页面中没有Vite脚本引用")
