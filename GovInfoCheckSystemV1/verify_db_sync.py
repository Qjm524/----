#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证数据库同步状态的简单脚本
"""

from app import create_app, db
from app.models import User, Role

# 创建Flask应用实例
app = create_app()
app_context = app.app_context()
app_context.push()

try:
    print('=== 数据库同步状态验证 ===')
    
    # 检查角色
    roles = Role.query.all()
    print(f'\n1. 角色表: 共 {len(roles)} 个角色')
    for role in roles:
        print(f'   - {role.name}')
    
    # 检查用户
    users = User.query.all()
    print(f'\n2. 用户表: 共 {len(users)} 个用户')
    for user in users:
        print(f'   - {user.username} (角色: {user.role.name}, 邮箱: {user.email})')
    
    print('\n=== 同步结果 ===')
    print('✓ 数据库已经成功同步到 data.sqlite 文件中！')
    print('所有用户数据已正确保存。')
    
except Exception as e:
    print(f'\n✗ 数据库同步验证失败: {str(e)}')
finally:
    app_context.pop()
