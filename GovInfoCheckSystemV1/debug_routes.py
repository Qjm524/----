from app import create_app

app = create_app()

print("应用中注册的所有路由:")
for rule in app.url_map.iter_rules():
    print(f"路径: {rule}, 端点: {rule.endpoint}, 方法: {list(rule.methods)}")
