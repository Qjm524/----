from app import create_app, db
from app.models import User, Role

app = create_app()

with app.app_context():
    # 检查角色表
    roles = Role.query.all()
    print("数据库中的角色:", roles)
    
    # 检查用户表
    users = User.query.all()
    print("数据库中的用户:", users)
    
    # 如果没有用户，创建一个管理员用户
    if not users:
        print("没有用户，创建管理员用户...")
        
        # 确保有管理员角色
        admin_role = Role.query.filter_by(name='管理员').first()
        if not admin_role:
            admin_role = Role(name='管理员', description='系统管理员')
            db.session.add(admin_role)
            
        # 创建管理员用户
        admin_user = User(username='admin', email='admin@example.com', role=admin_role)
        admin_user.set_password('000000')
        db.session.add(admin_user)
        db.session.commit()
        print("管理员用户创建成功:", admin_user)
    else:
        # 显示现有用户详情
        for user in users:
            print(f"用户: {user.username}, 邮箱: {user.email}, 角色: {user.role.name if user.role else '无'}")
