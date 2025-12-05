#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
检查数据库同步情况
"""

import os
from app import create_app, db
from app.models import User, Role

# 创建Flask应用实例
app = create_app()
app_context = app.app_context()
app_context.push()

try:
    # 检查数据库文件是否存在
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.sqlite')
    if os.path.exists(db_path):
        print(f'✓ 数据库文件 {db_path} 存在')
        
        # 检查文件大小
        file_size = os.path.getsize(db_path)
        print(f'  数据库文件大小: {file_size} 字节')
    else:
        print(f'✗ 数据库文件 {db_path} 不存在')
        exit(1)
    
    # 查询数据库中的用户和角色
    print('\n数据库内容检查:')
    
    # 检查角色表
    roles = Role.query.all()
    print(f'✓ 角色表包含 {len(roles)} 个角色:')
    for role in roles:
        print(f'  - {role.name}')
    
    # 检查用户表
    users = User.query.all()
    print(f'✓ 用户表包含 {len(users)} 个用户:')
    for user in users:
        print(f'  - {user.username} (角色: {user.role.name}, 邮箱: {user.email})')
    
    # 验证我们之前创建的用户是否存在
    test_users = ['admin', 'wu', 'yu']
    print('\n验证测试用户是否存在:')
    for username in test_users:
        user = User.query.filter_by(username=username).first()
        if user:
            print(f'✓ 用户 {username} 存在，角色: {user.role.name}')
        else:
            print(f'✗ 用户 {username} 不存在')
    
    print('\n数据库同步检查完成！')
    
except Exception as e:
    print(f'检查过程中发生错误: {str(e)}')
    import traceback
    traceback.print_exc()
finally:
    app_context.pop()
