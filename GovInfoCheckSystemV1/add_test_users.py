#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
添加测试用户脚本
"""

from app import create_app, db
from app.models import User, Role

# 创建Flask应用实例
app = create_app()
app_context = app.app_context()
app_context.push()

try:
    # 获取普通用户角色
    user_role = Role.query.filter_by(name='普通用户').first()
    if not user_role:
        print('错误: 普通用户角色不存在')
        exit(1)
    
    # 创建用户wu
    if not User.query.filter_by(username='wu').first():
        user_wu = User(
            username='wu',
            email='wu@example.com',
            role_id=user_role.id
        )
        user_wu.set_password('000000')
        db.session.add(user_wu)
        print('用户wu创建成功')
    else:
        print('用户wu已存在')
    
    # 创建用户yu
    if not User.query.filter_by(username='yu').first():
        user_yu = User(
            username='yu',
            email='yu@example.com',
            role_id=user_role.id
        )
        user_yu.set_password('000000')
        db.session.add(user_yu)
        print('用户yu创建成功')
    else:
        print('用户yu已存在')
    
    # 提交数据库变更
    db.session.commit()
    print('所有用户创建完成')
    
except Exception as e:
    db.session.rollback()
    print(f'创建用户时发生错误: {str(e)}')
finally:
    app_context.pop()
