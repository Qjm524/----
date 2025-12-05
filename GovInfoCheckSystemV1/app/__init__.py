from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf import CSRFProtect

# 创建数据库实例
db = SQLAlchemy()
migrate = Migrate()

# 创建登录管理器实例
login_manager = LoginManager()

# 创建CSRF保护实例
csrf = CSRFProtect()
login_manager.login_view = 'main.login'  # 设置登录页面的端点
login_manager.login_message_category = 'info'  # 设置登录消息的类别

def create_app(config_name=None):
    # 创建Flask应用实例
    import os
    app = Flask(__name__, 
                template_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates')),
                static_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static')))
    
    # 配置应用 - 直接设置配置
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///../data.sqlite'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['DEBUG'] = True
    
    # 如果有配置名称，使用对象配置覆盖默认配置
    if config_name:
        app.config.from_object(config_name)
    
    # 初始化数据库
    db.init_app(app)
    migrate.init_app(app, db)
    
    # 初始化登录管理器
    login_manager.init_app(app)
    
    # 初始化CSRF保护
    csrf.init_app(app)
    
    # 导入User模型，避免循环导入
    from app.models import User, Role
    
    # 注册用户加载回调函数
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))
    
    # 注册蓝图
    from app.views import main_bp
    app.register_blueprint(main_bp)

    # 确保数据库表已创建（避免新增模型未建表）
    with app.app_context():
        try:
            db.create_all()
        except Exception as e:
            app.logger.warning(f"数据库初始化失败: {e}")
    
    return app
