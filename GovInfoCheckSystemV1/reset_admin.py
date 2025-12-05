from app import create_app, db
from app.models import User, Role

app = create_app()

with app.app_context():
    admin_role = Role.query.filter_by(name='管理员').first()
    if not admin_role:
        admin_role = Role(name='管理员', permissions=255)
        db.session.add(admin_role)
        db.session.commit()
        print('创建管理员角色')
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(username='admin', email='admin@example.com', role_id=admin_role.id)
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        db.session.commit()
        print('创建管理员用户: admin/admin123')
    else:
        # 强制重置密码并确保角色为管理员
        admin_user.set_password('admin123')
        admin_user.role_id = admin_role.id
        db.session.commit()
        print('已重置管理员用户密码为 admin123 并确保角色为管理员')
