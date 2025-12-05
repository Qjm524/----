import requests
from bs4 import BeautifulSoup

# 测试服务器是否正常响应
def test_server_running():
    # 测试登录页面是否可以访问
    login_url = "http://127.0.0.1:5000/login"
    response = requests.get(login_url)
    
    print(f"登录页面状态码: {response.status_code}")
    
    if response.status_code == 200:
        # 检查页面是否包含登录表单
        soup = BeautifulSoup(response.text, 'html.parser')
        form = soup.find('form')
        if form:
            print("✓ 登录页面包含表单")
        else:
            print("✗ 登录页面不包含表单")
    else:
        print(f"✗ 登录页面访问失败: {response.status_code}")
    
    # 测试登录功能
    test_login()

def test_login():
    login_url = "http://127.0.0.1:5000/login"
    data = {
        "username": "admin",
        "password": "000000"
    }
    
    print("\n测试登录功能...")
    response = requests.post(login_url, data=data, allow_redirects=False)
    
    print(f"登录请求状态码: {response.status_code}")
    
    if response.status_code == 302:
        print("✓ 登录成功，正在重定向")
        redirect_url = response.headers.get('Location')
        print(f"重定向URL: {redirect_url}")
        
        # 测试重定向后的页面
        full_redirect_url = f"http://127.0.0.1:5000{redirect_url}" if redirect_url.startswith('/') else redirect_url
        response = requests.get(full_redirect_url)
        print(f"重定向后页面状态码: {response.status_code}")
        
        if response.status_code == 200:
            print("✓ 主页面访问成功")
        else:
            print(f"✗ 主页面访问失败: {response.status_code}")
    else:
        print(f"✗ 登录失败: {response.status_code}")

if __name__ == "__main__":
    test_server_running()