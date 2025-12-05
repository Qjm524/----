import requests

# 测试登录功能
def test_login():
    url = 'http://127.0.0.1:5000/login'
    
    # 登录请求数据
    login_data = {
        'username': 'admin',
        'password': '000000',
        'remember': 'on'
    }
    
    print("发送登录请求...")
    response = requests.post(url, data=login_data, allow_redirects=False)
    
    print(f"状态码: {response.status_code}")
    print(f"响应头: {response.headers}")
    print(f"响应内容: {response.text}")
    
    if response.status_code == 302:
        location = response.headers.get('Location')
        print(f"重定向到: {location}")
        
        # 跟随重定向
        cookies = response.cookies
        redirect_url = f'http://127.0.0.1:5000{location}'
        print(f"完整重定向URL: {redirect_url}")
        
        response = requests.get(redirect_url, cookies=cookies, allow_redirects=False)
        
        print(f"\n重定向后状态码: {response.status_code}")
        print(f"重定向后响应头: {response.headers}")
        print(f"重定向后响应内容: {response.text[:500]}...")

if __name__ == '__main__':
    test_login()
