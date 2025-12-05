from app import create_app, db
from app.models import SystemSetting

app = create_app()

with app.app_context():
    # 获取第一个系统设置记录，如果不存在则创建
    setting = SystemSetting.query.first()
    if not setting:
        setting = SystemSetting()
        db.session.add(setting)
    
    # 更新应用名称
    setting.app_name = '政企智能舆情分析报系统'
    db.session.commit()
    print(f"System setting updated: app_name set to '{setting.app_name}'")
