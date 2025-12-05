from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class User(UserMixin, db.Model):
    """用户模型"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    password_hash = db.Column(db.String(128))
    email = db.Column(db.String(120), index=True, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'))
    
    # 设置默认角色为普通用户
    def __init__(self, **kwargs):
        super(User, self).__init__(**kwargs)
        if self.role is None:
            self.role = Role.query.filter_by(name='普通用户').first()
    
    def set_password(self, password):
        """设置密码哈希"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def has_permission(self, permission):
        """检查用户是否有指定权限"""
        return self.role is not None and permission in self.role.permissions
    
    def is_administrator(self):
        """检查用户是否是管理员"""
        return self.role is not None and self.role.name == '管理员'
    
    def __repr__(self):
        return f'<User {self.username}>'

class Role(db.Model):
    """角色模型"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True)
    permissions = db.Column(db.Integer, default=0)
    users = db.relationship('User', backref='role', lazy='dynamic')
    
    def __repr__(self):
        return f'<Role {self.name}>'

class Post(db.Model):
    """舆情帖子模型"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    source = db.Column(db.String(100))
    url = db.Column(db.String(500))
    author = db.Column(db.String(100))
    publish_time = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    status = db.Column(db.Integer, default=0)  # 0:待审核, 1:已审核, 2:已删除
    
    def __repr__(self):
        return f'<Post {self.title}>'

class Comment(db.Model):
    """评论模型"""
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'))
    content = db.Column(db.Text)
    author = db.Column(db.String(100))
    publish_time = db.Column(db.DateTime, default=datetime.utcnow)
    sentiment = db.Column(db.Integer, default=0)  # 0:中性, 1:正面, -1:负面
    
    post = db.relationship('Post', backref=db.backref('comments', lazy='dynamic'))
    
    def __repr__(self):
        return f'<Comment {self.id}>'


class SystemSetting(db.Model):
    """系统设置模型"""
    id = db.Column(db.Integer, primary_key=True)
    app_name = db.Column(db.String(200), default='政企智能舆情分析报系统')
    logo_url = db.Column(db.String(500), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<SystemSetting {self.app_name}>'


class CrawlTask(db.Model):
    """采集任务模型"""
    id = db.Column(db.Integer, primary_key=True)
    keyword = db.Column(db.String(200), nullable=False)  # 采集关键词
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 关联用户
    status = db.Column(db.Integer, default=0)  # 0:等待中, 1:进行中, 2:已完成, 3:失败
    total_items = db.Column(db.Integer, default=0)  # 总采集数量
    crawled_items = db.Column(db.Integer, default=0)  # 已采集数量
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    error_message = db.Column(db.Text, default='')  # 错误信息
    
    user = db.relationship('User', backref=db.backref('crawl_tasks', lazy='dynamic'))
    crawl_data = db.relationship('CrawlData', backref='task', lazy='dynamic')
    
    def __repr__(self):
        return f'<CrawlTask {self.keyword} - {self.status}>'


class CrawlData(db.Model):
    """基础采集数据模型"""
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('crawl_task.id'))  # 关联采集任务
    title = db.Column(db.String(500), nullable=False)  # 标题
    cover_image = db.Column(db.String(500), default='')  # 封面图片URL
    source = db.Column(db.String(100), default='')  # 来源
    source_url = db.Column(db.String(1000), nullable=False)  # 原地址
    publish_time = db.Column(db.DateTime, default=datetime.utcnow)  # 发布时间
    content_summary = db.Column(db.Text, default='')  # 内容摘要
    deep_crawled = db.Column(db.Boolean, default=False)  # 是否已深度采集
    stored = db.Column(db.Boolean, default=False)  # 是否已存储到数据库
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    deep_crawl_data = db.relationship('DeepCrawlData', backref='crawl_data', uselist=False, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<CrawlData {self.title}>'


class DeepCrawlData(db.Model):
    """深度采集数据模型"""
    id = db.Column(db.Integer, primary_key=True)
    crawl_data_id = db.Column(db.Integer, db.ForeignKey('crawl_data.id'), unique=True)  # 关联基础采集数据
    full_content = db.Column(db.Text, default='')  # 完整内容
    author = db.Column(db.String(100), default='')  # 作者
    tags = db.Column(db.Text, default='[]')  # 标签（JSON格式存储）
    comments_count = db.Column(db.Integer, default=0)  # 评论数量
    likes_count = db.Column(db.Integer, default=0)  # 点赞数量
    shares_count = db.Column(db.Integer, default=0)  # 分享数量
    crawled_at = db.Column(db.DateTime, default=datetime.utcnow)  # 深度采集时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<DeepCrawlData {self.crawl_data_id}>'

class CrawlRule(db.Model):
    """采集规则模型：按站点配置 XPath 与请求头"""
    id = db.Column(db.Integer, primary_key=True)
    site_name = db.Column(db.String(255), default='')  # 站点名称
    site = db.Column(db.String(255), nullable=False, index=True)  # 站点域名或标识，例如 www.scpublic.cn
    title_xpath = db.Column(db.String(500), default='')  # 标题 XPath
    content_xpath = db.Column(db.String(1000), default='')  # 详情内容 XPath
    request_headers = db.Column(db.Text, default='{}')  # 请求头（JSON文本）
    enabled = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<CrawlRule {self.site}>'
