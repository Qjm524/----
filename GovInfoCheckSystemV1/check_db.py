from app import create_app, db
from app.models import User, Role

# 创建应用实例
app = create_app()

with app.app_context():
    # 检查role表是否存在
    role_table_exists = db.inspect(db.engine).has_table('role')
    print('Role table exists:', role_table_exists)
    
    # 检查user表的列
    if db.inspect(db.engine).has_table('user'):
        user_columns = db.inspect(db.engine).get_columns('user')
        print('User table columns:')
        for column in user_columns:
            print(f'  - {column["name"]} ({column["type"]})')