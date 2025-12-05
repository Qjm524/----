import requests
import os

# 确保logs目录存在
os.makedirs('logs', exist_ok=True)

def get_sample_html(keyword):
    """获取凤凰网搜索结果的样本HTML"""
    url = f"https://so.ifeng.com/?q={requests.utils.quote(keyword)}&c=1"
    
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
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # 保存样本HTML
        with open('ifeng_search_sample.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        
        print(f"样本HTML已保存到: ifeng_search_sample.html")
        print(f"状态码: {response.status_code}")
        print(f"内容长度: {len(response.text)} 字符")
        
    except requests.RequestException as e:
        print(f"获取样本失败: {str(e)}")

if __name__ == "__main__":
    keyword = "科技"
    get_sample_html(keyword)