from app import create_app, db
from app.models import User, Role

# 创建应用实例
app = create_app()

with app.app_context():
    # 检查是否需要添加role_id字段
    if db.inspect(db.engine).has_table('user'):
        user_columns = db.inspect(db.engine).get_columns('user')
        has_role_id = any(column['name'] == 'role_id' for column in user_columns)
        
        if not has_role_id:
            # 添加role_id字段（SQLite不支持在ALTER TABLE中添加外键约束）
            print('Adding role_id column to user table...')
            with db.engine.connect() as connection:
                connection.execute(db.text('ALTER TABLE user ADD COLUMN role_id INTEGER'))
                connection.commit()
            print('Added role_id column to user table')
        else:
            print('role_id column already exists in user table')
    
    # 检查是否有默认角色，如果没有则创建
    if not Role.query.filter_by(name='普通用户').first():
        print('Creating default roles...')
        # 创建普通用户角色
        user_role = Role(name='普通用户', permissions=1)
        db.session.add(user_role)
        
        # 创建管理员角色
        admin_role = Role(name='管理员', permissions=255)
        db.session.add(admin_role)
        
        db.session.commit()
        print('Created default roles')
    else:
        print('Default roles already exist')
    
    # 检查是否有管理员用户，如果没有则创建
    if not User.query.filter_by(role_id=Role.query.filter_by(name='管理员').first().id).first():
        print('Creating admin user...')
        admin_role = Role.query.filter_by(name='管理员').first()
        admin_user = User(username='admin', email='admin@example.com', role_id=admin_role.id)
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        db.session.commit()
        print('Created admin user with username: admin, password: admin123')
    else:
        print('Admin user already exists')