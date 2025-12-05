import requests
from bs4 import BeautifulSoup

BASE = 'http://127.0.0.1:5000'
s = requests.Session()

print('访问登录页...')
r1 = s.get(f'{BASE}/login')
print('GET /login', r1.status_code)

print('提交登录...')
login_data = {
    'username': 'admin',
    'password': 'admin123',
    'remember': 'on'
}
r2 = s.post(f'{BASE}/login', data=login_data, allow_redirects=True)
print('POST /login', r2.status_code)
print('重定向历史:', [resp.status_code for resp in r2.history])
print('当前URL:', r2.url)
print('Cookies:', s.cookies.get_dict())

print('访问 /admin ...')
r_admin = s.get(f'{BASE}/admin', allow_redirects=False)
print('GET /admin', r_admin.status_code)

print('访问 /admin/crawl_management ...')
r_mgmt = s.get(f'{BASE}/admin/crawl_management', allow_redirects=False)
print('GET /admin/crawl_management', r_mgmt.status_code)
if r_mgmt.status_code == 200:
    soup = BeautifulSoup(r_mgmt.text, 'html.parser')
    csrf = None
    meta = soup.select_one('meta[name="csrf-token"]')
    if meta and meta.has_attr('content'):
        csrf = meta['content']
    else:
        token_input = soup.find('input', {'name': 'csrf_token'})
        csrf = token_input['value'] if token_input and token_input.has_attr('value') else None
    print('CSRF令牌:', csrf)
else:
    csrf = None

print('调用 /admin/api/crawl ...')
headers = {}
if csrf:
    headers['X-CSRFToken'] = csrf
headers['Referer'] = f'{BASE}/admin/crawl_management'
headers['Content-Type'] = 'application/x-www-form-urlencoded'
body = { 'keyword': '科技', 'source': 'baidu' }
if csrf:
    body['csrf_token'] = csrf

r_api = s.post(f'{BASE}/admin/api/crawl', data=body, headers=headers)
print('POST /admin/api/crawl', r_api.status_code)
print('响应前200字节:', r_api.text[:200])
try:
    j = r_api.json()
    print('JSON success:', j.get('success'))
    print('返回条数:', len(j.get('data', {}).get('crawl_data', [])))
    if j.get('data', {}).get('crawl_data'):
        print('示例标题:', j['data']['crawl_data'][0]['title'])
except Exception as e:
    print('解析JSON失败:', e)