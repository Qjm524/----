from bs4 import BeautifulSoup
import re

# 读取debug_response.html文件
with open('debug_response.html', 'r', encoding='utf-8') as f:
    html_content = f.read()

# 解析HTML
print("开始解析HTML...")
soup = BeautifulSoup(html_content, 'html.parser')

# 打印页面标题
print(f"页面标题: {soup.title.text if soup.title else '无标题'}")

# 查找所有script标签
scripts = soup.find_all('script')
print(f"\n找到 {len(scripts)} 个script标签")

# 分析每个script标签，查找可能的数据
for i, script in enumerate(scripts[:5]):  # 只分析前5个script标签
    content = script.string
    if not content:
        continue
    
    # 查找包含数据的变量
    if any(keyword in content for keyword in ['allData', 'newsList', 'searchData', 'searchList', 'data']):
        print(f"\n脚本 {i+1} 包含可能的数据变量")
        
        # 查找变量定义
        var_defs = re.findall(r'var\s+(\w+)\s*=\s*(\{.*?\});', content, re.DOTALL)
        for var_name, var_content in var_defs:
            print(f"  变量: {var_name}")
            try:
                # 尝试解析JSON
                import json
                data = json.loads(var_content)
                print(f"  变量类型: {type(data)}")
                if isinstance(data, dict):
                    print(f"  键: {list(data.keys())}")
            except:
                # 如果JSON解析失败，显示前100个字符
                print(f"  内容前100字符: {var_content[:100]}...")

# 查找所有div标签，统计不同的class
print(f"\n开始统计div标签的class...")
div_classes = {}
for div in soup.find_all('div'):
    if 'class' in div.attrs:
        classes = div['class']
        for cls in classes:
            if cls:
                div_classes[cls] = div_classes.get(cls, 0) + 1

# 按出现次数排序
sorted_classes = sorted(div_classes.items(), key=lambda x: x[1], reverse=True)
print(f"\n找到 {len(sorted_classes)} 种不同的div class")
print("出现次数最多的前20个class:")
for cls, count in sorted_classes[:20]:
    print(f"  {cls}: {count}次")

# 查找所有包含"list"或"item"的class
print(f"\n包含'list'或'item'的class:")
for cls, count in sorted_classes:
    if 'list' in cls.lower() or 'item' in cls.lower():
        print(f"  {cls}: {count}次")

# 打印body内容的长度
body = soup.find('body')
print(f"\nbody内容长度: {len(str(body))}字符")
