from app import create_app, db
from app.models import User, Role

app = create_app()

with app.app_context():
    # 检查角色表
    roles = Role.query.all()
    print("数据库中的角色:")
    for role in roles:
        print(f"ID: {role.id}, 名称: {role.name}, 权限: {role.permissions}")
    
    # 确保有管理员角色
    admin_role = Role.query.filter_by(name='管理员').first()
    if not admin_role:
        print("创建管理员角色...")
        admin_role = Role(name='管理员', permissions=255)
        db.session.add(admin_role)
        db.session.commit()
    
    # 确保有普通用户角色
    user_role = Role.query.filter_by(name='普通用户').first()
    if not user_role:
        print("创建普通用户角色...")
        user_role = Role(name='普通用户', permissions=1)
        db.session.add(user_role)
        db.session.commit()
    
    # 检查用户表
    users = User.query.all()
    print("\n数据库中的用户:")
    for user in users:
        print(f"ID: {user.id}, 用户名: {user.username}, 邮箱: {user.email}, 角色: {user.role.name if user.role else '无'}")
        print(f"密码验证('000000'): {user.check_password('000000')}")
    
    # 重新创建管理员用户
    print("\n重新创建管理员用户...")
    User.query.filter_by(username='admin').delete()
    db.session.commit()
    
    admin_user = User(username='admin', email='admin@example.com', role=admin_role)
    admin_user.set_password('000000')
    db.session.add(admin_user)
    db.session.commit()
    
    print(f"\n新创建的管理员用户:")
    print(f"ID: {admin_user.id}, 用户名: {admin_user.username}, 邮箱: {admin_user.email}, 角色: {admin_user.role.name}")
    print(f"密码验证('000000'): {admin_user.check_password('000000')}")
    print(f"是否为管理员: {admin_user.is_administrator()}")
