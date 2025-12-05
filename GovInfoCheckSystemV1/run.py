# 应用启动文件

from app import create_app, db

# 创建应用实例
app = create_app()

if __name__ == '__main__':
    # 启动应用
    app.run()
