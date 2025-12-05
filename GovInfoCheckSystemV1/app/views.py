from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session
from datetime import datetime
from app.models import Post, Comment, User, Role, SystemSetting, CrawlTask, CrawlData, DeepCrawlData, CrawlRule
from app import db
from flask_login import login_user, logout_user, login_required, current_user
# 导入爬虫模块
from app.crawler import PhoenixNewsCrawler
import logging
from sqlalchemy import or_
import json
from urllib.parse import urlparse
import requests
from pyppeteer_crawler import PyppeteerPhoenixCrawler

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 定义权限检查装饰器
def admin_required(f):
    """确保只有管理员可以访问的装饰器"""
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_administrator():
            abort(403)  # 403 Forbidden
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    wrapper.__doc__ = f.__doc__
    return wrapper

# 创建蓝图
main_bp = Blueprint('main', __name__)

# 添加一个简单的测试路由，用于调试POST请求和会话
@main_bp.route('/test', methods=['GET', 'POST'])
def test():
    """测试路由"""
    print("=== 测试请求调试信息 ===")
    print("请求方法:", request.method)
    print("表单数据:", request.form)
    print("会话数据:", session)
    
    if request.method == 'POST':
        session['test_data'] = request.form.get('test_input', 'default')
        return f"POST请求成功，会话数据已设置: {session['test_data']}"
    
    return '''
    <form method="post">
        <input type="text" name="test_input" placeholder="输入测试数据">
        <button type="submit">提交</button>
    </form>
    <p>当前会话数据: {}</p>
    '''.format(session.get('test_data'))

@main_bp.route('/')
def index():
    """首页"""
    posts = Post.query.order_by(Post.created_at.desc()).limit(10).all()
    return render_template('index.html', posts=posts)

# 新增：返回最新帖子（支持主题过滤）
@main_bp.route('/api/latest_posts')
def api_latest_posts():
    """返回最新帖子列表，支持按主题关键字过滤（如 AI/人工智能）"""
    topic = request.args.get('topic', '').strip()
    query = Post.query
    if topic:
        if topic.lower() in ['ai', '人工智能']:
            filters = [
                Post.title.ilike('%AI%'),
                Post.title.ilike('%人工智能%'),
                Post.content.ilike('%AI%'),
                Post.content.ilike('%人工智能%')
            ]
        else:
            like = f"%{topic}%"
            filters = [Post.title.ilike(like), Post.content.ilike(like)]
        query = query.filter(or_(*filters))
    posts = query.order_by(Post.created_at.desc()).limit(10).all()
    return {
        'success': True,
        'data': [
            {
                'id': p.id,
                'title': p.title,
                'summary': (p.content[:100] if p.content else ''),
                'created_at': p.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'status': p.status
            } for p in posts
        ]
    }

# 新增：凤凰网AI主题最新内容（最多3条）
@main_bp.route('/api/ai_phoenix_latest')
def api_ai_phoenix_latest():
    """从凤凰网抓取与AI主题相关的最新内容，返回最多3条。"""
    keywords_param = request.args.get('keywords', 'AI,人工智能,大模型,AIGC')
    keywords = [k.strip() for k in keywords_param.split(',') if k.strip()]
    
    crawler = PyppeteerPhoenixCrawler()
    collected = []
    seen_urls = set()
    import asyncio

    try:
        for kw in keywords:
            try:
                news_list = asyncio.run(crawler.crawl(kw))
                
                for n in news_list:
                    src = n.get('source', '')
                    url = n.get('url', '')
                    if not url or url in seen_urls:
                        continue
                    # 过滤来源为凤凰网（或URL包含 ifeng）
                    if ('凤凰' in src) or ('凤凰网' in src) or ('ifeng' in url):
                        seen_urls.add(url)
                        collected.append({
                            'title': n.get('title', ''),
                            'url': url,
                            'summary': n.get('summary', '') or (n.get('content', '')[:100] if n.get('content') else ''),
                            'cover': n.get('cover', ''),
                            'source': src or '凤凰网'
                        })
                        # 最多只取3条
                        if len(collected) >= 3:
                            break
                if len(collected) >= 3:
                    break
            except Exception as e:
                current_app.logger.error(f"爬取凤凰网 '{kw}' 主题时出错: {e}")
                continue
    finally:
        # 确保浏览器被关闭
        asyncio.run(crawler.close())

    return jsonify({
        'success': True,
        'data': collected
    })

# 搜索接口
@main_bp.route('/search', methods=['GET', 'POST'])
def search():
    """搜索页面"""
    if request.method == 'POST':
        keyword = request.form['keyword']
        return redirect(url_for('main.search_results', keyword=keyword))
    return render_template('search.html')

@main_bp.route('/search_results')
def search_results():
    """搜索结果页面"""
    keyword = request.args.get('keyword', '')
    if not keyword:
        return redirect(url_for('main.search'))
    
    try:
        # 使用爬虫获取搜索结果
        crawler = PhoenixNewsCrawler()
        news_list = crawler.crawl(keyword)
        logger.info(f"成功获取{len(news_list)}条搜索结果")
        return render_template('search_results.html', keyword=keyword, news_list=news_list)
    except Exception as e:
        logger.error(f"搜索出错: {str(e)}")
        flash(f"搜索出错: {str(e)}", 'error')
        return redirect(url_for('main.search'))

@main_bp.route('/post/<int:post_id>')
def post_detail(post_id):
    """帖子详情页"""
    post = Post.query.get_or_404(post_id)
    return render_template('post_detail.html', post=post)

@main_bp.route('/posts')
def posts():
    """所有帖子列表"""
    page = request.args.get('page', 1, type=int)
    pagination = Post.query.order_by(Post.created_at.desc()).paginate(page=page, per_page=10)
    posts = pagination.items
    return render_template('posts.html', posts=posts, pagination=pagination)

from app import csrf

@main_bp.route('/login', methods=['GET', 'POST'])
@csrf.exempt  # 临时禁用CSRF保护来测试
def login():
    """登录页面"""
    # 如果用户已经登录，重定向到首页
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        print("=== 登录请求调试信息 ===")
        print("请求头:", request.headers)
        print("表单数据:", request.form)
        print("CSRF令牌:", request.form.get('csrf_token'))
        print("请求方法:", request.method)
        
        try:
            username = request.form['username']
            password = request.form['password']
            remember = request.form.get('remember') == 'on'
            
            print(f"用户名: {username}, 密码: {password}, 记住我: {remember}")
            
            # 查找用户
            user = User.query.filter_by(username=username).first()
            print(f"找到用户: {user}")
            
            # 验证用户和密码
            if user is None or not user.check_password(password):
                flash('用户名或密码错误', 'error')
                print("用户名或密码错误")
                return redirect(url_for('main.login'))
            
            # 登录用户
            login_user(user, remember=remember)
            print("用户登录成功")
            
            # 重定向到首页
            return redirect(url_for('main.index'))
        except Exception as e:
            print(f"登录过程中发生错误: {e}")
            import traceback
            traceback.print_exc()
            flash('登录过程中发生错误', 'error')
            return redirect(url_for('main.login'))
    
    return render_template('login.html')

@main_bp.route('/logout')
def logout():
    """退出登录"""
    logout_user()
    return redirect(url_for('main.login'))

@main_bp.route('/admin')
@admin_required
def admin():
    """后台管理首页"""
    return render_template('admin/index.html')


@main_bp.route('/admin/users', methods=['GET', 'POST'])
@admin_required
def user_management():
    """用户管理页面"""
    if request.method == 'GET':
        # 获取所有用户和角色
        users = User.query.all()
        roles = Role.query.all()
        return render_template('admin/user_management.html', users=users, roles=roles)
    elif request.method == 'POST':
        # 添加新用户
        try:
            data = request.get_json()
            
            # 检查用户名是否已存在
            if User.query.filter_by(username=data['username']).first():
                return {'success': False, 'message': '用户名已存在'}
            
            # 检查邮箱是否已存在
            if User.query.filter_by(email=data['email']).first():
                return {'success': False, 'message': '邮箱已存在'}
            
            # 创建新用户
            user = User(
                username=data['username'],
                email=data['email'],
                role_id=data['role_id']
            )
            user.set_password(data['password'])
            
            db.session.add(user)
            db.session.commit()
            
            return {'success': True, 'message': '用户添加成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}


@main_bp.route('/admin/users/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
@admin_required
def manage_user(user_id):
    """管理单个用户"""
    user = User.query.get_or_404(user_id)
    
    if request.method == 'GET':
        # 获取用户信息
        return {
            'success': True,
            'data': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role_id': user.role_id
            }
        }
    
    elif request.method == 'PUT':
        # 更新用户信息
        try:
            data = request.get_json()
            
            # 检查用户名是否已存在（排除当前用户）
            if User.query.filter_by(username=data['username']).filter(User.id != user_id).first():
                return {'success': False, 'message': '用户名已存在'}
            
            # 检查邮箱是否已存在（排除当前用户）
            if User.query.filter_by(email=data['email']).filter(User.id != user_id).first():
                return {'success': False, 'message': '邮箱已存在'}
            
            # 更新用户信息
            user.username = data['username']
            user.email = data['email']
            user.role_id = data['role_id']
            
            # 如果提供了密码，则更新密码
            if data.get('password'):
                user.set_password(data['password'])
            
            db.session.commit()
            
            return {'success': True, 'message': '用户更新成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}
    
    elif request.method == 'DELETE':
        # 删除用户
        try:
            db.session.delete(user)
            db.session.commit()
            return {'success': True, 'message': '用户删除成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}


@main_bp.route('/admin/roles', methods=['GET', 'POST'])
@admin_required
def role_management():
    """角色管理页面"""
    if request.method == 'GET':
        # 获取所有角色
        roles = Role.query.all()
        return render_template('admin/role_management.html', roles=roles)
    elif request.method == 'POST':
        # 添加新角色
        try:
            data = request.get_json()
            
            # 检查角色名称是否已存在
            if Role.query.filter_by(name=data['name']).first():
                return {'success': False, 'message': '角色名称已存在'}
            
            # 创建新角色
            role = Role(
                name=data['name'],
                description=data['description']
            )
            
            db.session.add(role)
            db.session.commit()
            
            return {'success': True, 'message': '角色添加成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}


@main_bp.route('/admin/roles/<int:role_id>', methods=['GET', 'PUT', 'DELETE'])
@admin_required
def manage_role(role_id):
    """管理单个角色"""
    role = Role.query.get_or_404(role_id)
    
    if request.method == 'GET':
        # 获取角色信息
        return {
            'id': role.id,
            'name': role.name,
            'description': role.description
        }
    
    elif request.method == 'PUT':
        # 更新角色信息
        try:
            data = request.get_json()
            
            # 检查角色名称是否已存在（排除当前角色）
            if Role.query.filter_by(name=data['name']).filter(Role.id != role_id).first():
                return {'success': False, 'message': '角色名称已存在'}
            
            # 更新角色信息
            role.name = data['name']
            role.description = data['description']
            
            db.session.commit()
            
            return {'success': True, 'message': '角色更新成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}
    
    elif request.method == 'DELETE':
        # 删除角色
        try:
            # 检查是否有用户使用该角色
            if User.query.filter_by(role_id=role_id).first():
                return {'success': False, 'message': '该角色正在被使用，无法删除'}
            
            db.session.delete(role)
            db.session.commit()
            return {'success': True, 'message': '角色删除成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}


@main_bp.route('/admin/settings', methods=['GET', 'POST'])
@admin_required
def system_settings():
    """系统设置页面"""
    # 获取系统设置，如果不存在则创建默认设置
    system_settings = SystemSetting.query.first()
    if not system_settings:
        system_settings = SystemSetting()
        db.session.add(system_settings)
        db.session.commit()
    
    if request.method == 'GET':
        # 获取统计数据
        user_count = User.query.count()
        role_count = Role.query.count()
        post_count = Post.query.count()
        comment_count = Comment.query.count()
        
        return render_template('admin/system_settings.html', 
                              system_settings=system_settings,
                              user_count=user_count,
                              role_count=role_count,
                              post_count=post_count,
                              comment_count=comment_count)
    
    elif request.method == 'POST':
        # 更新系统设置
        try:
            data = request.get_json()
            
            # 更新系统设置
            system_settings.app_name = data['app_name']
            system_settings.logo_url = data['logo_url']
            
            db.session.commit()
            
            return {'success': True, 'message': '系统设置保存成功'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}

@main_bp.route('/admin/crawl_management')
@admin_required
def crawl_management():
    """数据采集管理页面"""
    return render_template('admin/crawl_management.html')

@main_bp.route('/admin/data_warehouse')
@admin_required
def data_warehouse():
    """数据仓库页面：展示深度采集结果（每页6条）"""
    # 分页参数
    page = request.args.get('page', 1, type=int)
    per_page = 6
    # 获取深度采集数据（按ID升序，分页）
    pagination = DeepCrawlData.query.order_by(DeepCrawlData.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    items = pagination.items
    return render_template('admin/data_warehouse.html', items=items, pagination=pagination)

@main_bp.route('/admin/api/crawl', methods=['POST'])
@admin_required
def api_crawl():
    """API: 执行数据采集"""
    try:
        keyword = request.form.get('keyword', '')
        # 新增：读取来源参数，默认 phoenix
        source = request.form.get('source', 'phoenix')
        if not keyword:
            return {'success': False, 'message': '请输入关键词'}
        
        # 创建采集任务记录
        task = CrawlTask(
            keyword=keyword,
            user_id=current_user.id,
            status=1,  # 1:进行中
            total_items=0,
            crawled_items=0
        )
        db.session.add(task)
        db.session.commit()
        
        # 使用爬虫获取数据（新增：根据来源选择爬虫）
        from app.crawler import PhoenixNewsCrawler, BaiduNewsCrawler
        crawler = PhoenixNewsCrawler() if source != 'baidu' else BaiduNewsCrawler()
        news_list = crawler.crawl(keyword)
        
        # 更新任务状态
        task.status = 2  # 2:已完成
        task.total_items = len(news_list)
        task.crawled_items = len(news_list)
        
        # 保存采集数据
        crawl_data_list = []
        for news in news_list:
            # 处理日期时间
            publish_time = datetime.utcnow()
            if news.get('source_time'):
                try:
                    publish_time = datetime.strptime(news.get('source_time'), '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    pass
            
            crawl_data = CrawlData(
                task_id=task.id,
                title=news.get('title', ''),
                source_url=news.get('url', ''),
                source=news.get('source', ''),
                cover_image=news.get('cover', ''),
                content_summary=news.get('summary', ''),
                publish_time=publish_time
            )
            crawl_data_list.append(crawl_data)

        db.session.add_all(crawl_data_list)
        db.session.commit()
        
        return {
            'success': True, 
            'message': '采集完成',
            'data': {
                'task_id': task.id,
                'crawl_data': [{
                    'id': data.id,
                    'title': data.title,
                    'url': data.source_url,
                    'source_url': data.source_url,
                    'source': data.source,
                    'cover': data.cover_image,
                    'summary': data.content_summary,
                    'deep_crawled': data.deep_crawled
                } for data in crawl_data_list]
            }
        }
    except Exception as e:
        logger.error(f"采集失败: {str(e)}")
        return {'success': False, 'message': f'采集失败: {str(e)}'}

@main_bp.route('/admin/api/deep_crawl', methods=['POST'])
@admin_required
def api_deep_crawl():
    """API: 执行深度采集"""
    try:
        crawl_data_id = request.form.get('crawl_data_id', type=int)
        if not crawl_data_id:
            return {'success': False, 'message': '请选择要深度采集的数据'}
        
        # 获取基础采集数据
        crawl_data = CrawlData.query.get_or_404(crawl_data_id)
        
        # 检查是否已深度采集
        if crawl_data.deep_crawled:
            return {'success': False, 'message': '该数据已深度采集'}
        
        # 使用爬虫获取完整内容（这里简化处理，实际应该实现深度采集逻辑）
        from app.crawler import PhoenixNewsCrawler
        crawler = PhoenixNewsCrawler()
        # 这里应该有专门的深度采集方法，暂时用基础信息代替
        full_content = f"这是深度采集的完整内容：{crawl_data.content_summary}\n\n详细信息请访问原始链接：{crawl_data.source_url}"
        
        # 保存深度采集数据
        deep_crawl_data = DeepCrawlData(
            crawl_data_id=crawl_data_id,
            full_content=full_content,
            author='',
            tags='',
            crawled_at=datetime.now()
        )
        
        # 更新深度采集状态
        crawl_data.deep_crawled = True
        
        db.session.add(deep_crawl_data)
        db.session.commit()
        
        return {'success': True, 'message': '深度采集完成'}
    except Exception as e:
        logger.error(f"深度采集失败: {str(e)}")
        return {'success': False, 'message': f'深度采集失败: {str(e)}'}

@main_bp.route('/admin/api/save_data', methods=['POST'])
@admin_required
def api_save_data():
    """API: 保存采集数据到数据库"""
    try:
        data_ids = request.form.getlist('data_ids[]', type=int)
        if not data_ids:
            return {'success': False, 'message': '请选择要保存的数据'}
        
        saved_count = 0
        for data_id in data_ids:
            # 获取采集数据
            crawl_data = CrawlData.query.get_or_404(data_id)
            
            # 检查是否已保存
            if crawl_data.stored:
                continue
            
            # 创建Post对象
            post = Post(
                title=crawl_data.title,
                content=crawl_data.content_summary,
                author='system',
                source=crawl_data.source,
                url=crawl_data.source_url,
                created_at=crawl_data.created_at
            )
            
            # 如果有深度采集数据，使用完整内容
            if crawl_data.deep_crawl_data:
                post.content = crawl_data.deep_crawl_data.full_content
            
            db.session.add(post)
            
            # 更新保存状态
            crawl_data.stored = True
            saved_count += 1
        
        db.session.commit()
        
        return {'success': True, 'message': f'成功保存{saved_count}条数据到数据库'}
    except Exception as e:
        logger.error(f"保存数据失败: {str(e)}")
        db.session.rollback()
        return {'success': False, 'message': f'保存数据失败: {str(e)}'}

@main_bp.route('/admin/api/task_progress', methods=['GET'])
@admin_required
def api_task_progress():
    """API: 获取任务进度"""
    try:
        task_id = request.args.get('task_id', type=int)
        if not task_id:
            return {'success': False, 'message': '请提供任务ID'}
        
        task = CrawlTask.query.get_or_404(task_id)
        
        return {
            'success': True,
            'data': {
                'task_id': task.id,
                'status': task.status,
                'total_items': task.total_items,
                'processed_items': task.crawled_items,
                'progress': round((task.crawled_items / task.total_items) * 100) if task.total_items > 0 else 0
            }
        }
    except Exception as e:
        logger.error(f"获取进度失败: {str(e)}")
        return {'success': False, 'message': f'获取进度失败: {str(e)}'}

@main_bp.route('/admin/api/get_crawl_data', methods=['GET'])
@admin_required
def api_get_crawl_data():
    """API: 获取采集数据"""
    try:
        task_id = request.args.get('task_id', type=int)
        if not task_id:
            # 如果没有提供task_id，获取最近的采集任务
            task = CrawlTask.query.order_by(CrawlTask.created_at.desc()).first()
            if not task:
                return {'success': True, 'data': []}
            task_id = task.id
        
        # 获取采集数据
        crawl_data = CrawlData.query.filter_by(task_id=task_id).all()
        
        # 格式化返回数据
        result = []
        for data in crawl_data:
            result.append({
                'id': data.id,
                'title': data.title,
                'source_url': data.source_url,
                'source': data.source,
                'cover_image': data.cover_image,
                'content_summary': data.content_summary,
                'publish_time': data.publish_time,
                'deep_crawled': data.deep_crawled,
                'stored': data.stored
            })
        
        return {'success': True, 'data': result}
    except Exception as e:
        logger.error(f"获取采集数据失败: {str(e)}")
        return {'success': False, 'message': f'获取采集数据失败: {str(e)}'}


@main_bp.route('/admin/crawl_rules')
@admin_required
def crawl_rules():
    """采集规则库页面"""
    rules = CrawlRule.query.order_by(CrawlRule.id.asc()).all()
    return render_template('admin/crawl_rules.html', rules=rules)


def _parse_headers_text(headers_text: str) -> dict:
    """将用户粘贴的 request headers 文本转换为字典。
    支持两种格式：
    1) 每行 "Key: Value"
    2) 交替两行：第一行是 Key，下一行是 Value
    """
    if not headers_text:
        return {}
    lines = [l.strip() for l in headers_text.splitlines() if l.strip()]
    headers = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        # 如果包含冒号，按 key: value 解析
        if ':' in line:
            k, v = line.split(':', 1)
            k = k.strip()
            v = v.strip().strip('`').strip('"')  # 去除可能的反引号或引号
            headers[k.lower()] = v
            i += 1
        else:
            # 交替行：当前是 key，下一行是 value
            key = line.strip().strip('`').strip('"')
            val = ''
            if i + 1 < len(lines):
                val = lines[i + 1].strip().strip('`').strip('"')
                i += 2
            else:
                i += 1
            if key:
                headers[key.lower()] = val
    return headers


@main_bp.route('/admin/api/crawl_rules', methods=['GET', 'POST'])
@admin_required
def api_crawl_rules():
    """采集规则库：列表与新增"""
    if request.method == 'GET':
        rules = CrawlRule.query.order_by(CrawlRule.id.asc()).all()
        return {
            'success': True,
            'data': [
                {
                    'id': r.id,
                    'site': r.site,
                    'site_name': r.site_name, # 直接使用 r.site_name
                    'title_xpath': r.title_xpath,
                    'content_xpath': r.content_xpath,
                    'request_headers': (json.loads(r.request_headers or '{}') if r.request_headers else {}),
                    'enabled': r.enabled,
                    'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
                } for r in rules
            ]
        }
    else:
        data = request.get_json() or {}
        site = (data.get('site') or '').strip()
        site_name = (data.get('site_name') or '').strip() # 获取 site_name
        title_xpath = (data.get('title_xpath') or '').strip()
        content_xpath = (data.get('content_xpath') or '').strip()
        headers_raw = data.get('headers_raw')  # 文本形式
        request_headers_obj = data.get('request_headers')  # 直接传递对象
        # 解析 headers
        if request_headers_obj and isinstance(request_headers_obj, dict):
            headers_dict = {str(k).lower(): str(v) for k, v in request_headers_obj.items()}
        else:
            headers_dict = _parse_headers_text(headers_raw or '')
        if not site:
            return {'success': False, 'message': 'site 不能为空'}, 400
        # 创建规则
        rule = CrawlRule(
            site=site,
            site_name=site_name, # 保存 site_name
            title_xpath=title_xpath,
            content_xpath=content_xpath,
            request_headers=json.dumps(headers_dict, ensure_ascii=False),
            enabled=bool(data.get('enabled', True))
        )
        db.session.add(rule)
        db.session.commit()
        return {'success': True, 'message': '规则已新增', 'id': rule.id}


@main_bp.route('/admin/api/crawl_rules/<int:rule_id>', methods=['PUT', 'DELETE'])
@admin_required
def api_crawl_rule_detail(rule_id):
    """采集规则库：修改与删除"""
    rule = CrawlRule.query.get_or_404(rule_id)
    if request.method == 'DELETE':
        db.session.delete(rule)
        db.session.commit()
        return {'success': True, 'message': '规则已删除'}
    else:
        data = request.get_json() or {}
        # 更新字段
        if 'site' in data:
            rule.site = (data.get('site') or '').strip()
        if 'site_name' in data: # 添加对 site_name 的更新
            rule.site_name = (data.get('site_name') or '').strip()
        if 'title_xpath' in data:
            rule.title_xpath = (data.get('title_xpath') or '').strip()
        if 'content_xpath' in data:
            rule.content_xpath = (data.get('content_xpath') or '').strip()
        if 'enabled' in data:
            rule.enabled = bool(data.get('enabled'))
        # headers 更新
        headers_raw = data.get('headers_raw')
        request_headers_obj = data.get('request_headers')
        if headers_raw is not None or request_headers_obj is not None:
            if request_headers_obj and isinstance(request_headers_obj, dict):
                headers_dict = {str(k).lower(): str(v) for k, v in request_headers_obj.items()}
            else:
                headers_dict = _parse_headers_text(headers_raw or '')
            rule.request_headers = json.dumps(headers_dict, ensure_ascii=False)
        db.session.commit()
        return {'success': True, 'message': '规则已更新'}


@main_bp.route('/admin/api/deep_crawl_detail', methods=['POST'])
@admin_required
def api_deep_crawl_detail():
    """API: 基于规则库执行详细内容采集（支持批量）
    输入：
      - data_ids[]: CrawlData 的 ID 列表（也支持单个）
    逻辑：
      - 根据 CrawlData.source_url 提取站点域名，与 CrawlRule.site 匹配
      - 使用规则中的 XPath + 请求头对目标页解析，提取 标题+正文
      - 若规则失效，尝试启发式定位并自动更新规则库
    输出：
      - success, message, stats
    """
    try:
        if request.is_json:
            data = request.get_json()
            ids = data.get('data_ids', [])
            if not ids:
                single_id = data.get('crawl_data_id')
                if single_id:
                    ids = [int(single_id)]
        else:
            ids = request.form.getlist('data_ids[]', type=int)
            if not ids:
                single_id = request.form.get('crawl_data_id', type=int)
                if single_id:
                    ids = [single_id]

        if not ids:
            return {'success': False, 'message': '请提供需要详细采集的数据ID'}
    
        stats = { 'total': len(ids), 'success': 0, 'failed': 0, 'updated_rules': 0 }
        details = []
    
        # 辅助：匹配规则
        def match_rule_by_url(url: str):
            domain = urlparse(url).netloc or ''
            domain = domain.lower()
            if domain.startswith('www.'):
                domain_base = domain[4:]
            else:
                domain_base = domain
            # 精确匹配或模糊匹配
            rule = CrawlRule.query.filter(
                (CrawlRule.site == domain) |
                (CrawlRule.site == domain_base) |
                (CrawlRule.site.ilike(f"%{domain}%")) |
                (CrawlRule.site.ilike(f"%{domain_base}%"))
            ).filter(CrawlRule.enabled == True).first()
            return rule
    
        # 辅助：根据规则解析页面
        def parse_with_rule(url: str, rule: CrawlRule, text: str):
            title_text, content_text = '', ''
            used_title_xpath, used_content_xpath = rule.title_xpath or '', rule.content_xpath or ''
            updated_xpaths = False
            try:
                try:
                    from lxml import html as lxml_html
                    doc = lxml_html.fromstring(text)
                except Exception:
                    # lxml 不可用时退化为 BeautifulSoup（不支持XPath，只做内容兜底）
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(text, 'html.parser')
                    # 兜底提取：标题 (更全面的候选)
                    title_el = soup.find(['h1', 'h2', 'h3', 'title'])
                    title_text = (title_el.get_text(strip=True) if title_el else '')
                    # 兜底提取：正文（更多常见容器 class/id）
                    content_el = soup.find(
                        ['article', 'div', 'main'], 
                        lambda tag: tag.name == 'div' and (
                            any(cls in tag.get('class', []) for cls in ['content', 'article', 'main-content', 'entry-content', 'post-content']) or
                            any(id_ in tag.get('id', []) for id_ in ['content', 'article', 'main'])
                        )
                    )
                    if not content_el:
                         content_el = soup.find(['article', 'main'])

                    content_text = (content_el.get_text('\n', strip=True) if content_el else '')
                    return title_text, content_text, used_title_xpath, used_content_xpath, False
    
                # 使用当前XPath
                title_nodes = doc.xpath(used_title_xpath) if used_title_xpath else []
                content_nodes = doc.xpath(used_content_xpath) if used_content_xpath else []
                if title_nodes:
                    # 取第一个节点文本
                    try:
                        title_text = title_nodes[0].text_content().strip()
                    except Exception:
                        title_text = str(title_nodes[0]).strip()
                if content_nodes:
                    try:
                        content_text = '\n'.join([n.text_content().strip() for n in content_nodes if hasattr(n,'text_content')])
                        if not content_text and len(content_nodes)>0:
                            content_text = content_nodes[0].text_content().strip() if hasattr(content_nodes[0],'text_content') else str(content_nodes[0])
                    except Exception:
                        content_text = str(content_nodes[0])
    
                # 如果解析失败，尝试启发式定位并生成新的XPath
                if not title_text or not content_text:
                    # 启发式：标题候选
                    title_candidates = doc.xpath('//h1')
                    if not title_candidates:
                        title_candidates = doc.xpath('//h2')
                    if title_candidates and not title_text:
                        title_text = title_candidates[0].text_content().strip()
                        used_title_xpath = title_candidates[0].getroottree().getpath(title_candidates[0])
                        updated_xpaths = True
    
                    # 启发式：正文候选（带常见关键词的容器）
                    content_candidates = doc.xpath('//*[contains(@class, "content") or contains(@id, "content") or contains(@class, "article") or contains(@id, "article")]')
                    # 过滤太短的容器
                    best_node = None
                    best_len = 0
                    for node in content_candidates:
                        txt = node.text_content().strip()
                        l = len(txt)
                        if l > best_len:
                            best_len = l
                            best_node = node
                    if best_node and not content_text:
                        content_text = best_node.text_content().strip()
                        used_content_xpath = best_node.getroottree().getpath(best_node)
                        updated_xpaths = True
    
                return title_text, content_text, used_title_xpath, used_content_xpath, updated_xpaths
            except Exception as e:
                logger.error(f"规则解析失败: {e}")
                return '', '', used_title_xpath, used_content_xpath, False

        # 辅助：使用 headless 渲染页面后返回 HTML（提高动态站点解析成功率）
        def fetch_rendered_html(url: str, headers: dict) -> str:
            try:
                import asyncio
                from pyppeteer import launch
                async def run():
                    args = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage']
                    ua = headers.get('user-agent') or headers.get('User-Agent') or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
                    browser = await launch(headless=True, args=args, ignoreHTTPSErrors=True)
                    page = await browser.newPage()
                    await page.setUserAgent(ua)
                    # 额外请求头
                    extra = {}
                    lang = headers.get('accept-language') or headers.get('Accept-Language')
                    if lang:
                        extra['Accept-Language'] = lang
                    # Referer
                    try:
                        from urllib.parse import urlparse
                        u = urlparse(url)
                        origin = f"{u.scheme}://{u.netloc}"
                        extra['Referer'] = origin
                    except Exception:
                        pass
                    if extra:
                        await page.setExtraHTTPHeaders(extra)
                    # 注入 Cookie（如果规则提供）
                    cookie_str = headers.get('cookie') or headers.get('Cookie')
                    if cookie_str:
                        try:
                            from urllib.parse import urlparse
                            u = urlparse(url)
                            # 解析 "k=v; k2=v2" 格式
                            pairs = [p.strip() for p in cookie_str.split(';') if p.strip()]
                            cookies = []
                            for p in pairs:
                                if '=' in p:
                                    name, value = p.split('=', 1)
                                    cookies.append({ 'name': name.strip(), 'value': value.strip(), 'url': f"{u.scheme}://{u.netloc}" })
                            if cookies:
                                await page.setCookie(*cookies)
                        except Exception as e:
                            logger.error(f"注入 Cookie 失败: {e}")
                    await page.goto(url, waitUntil='networkidle2', timeout=30000)
                    await asyncio.sleep(2)
                    content = await page.content()
                    await browser.close()
                    return content
                try:
                    return asyncio.run(run())
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    return loop.run_until_complete(run())
            except Exception as e:
                logger.error(f"pyppeteer 渲染失败: {e}")
                return ''
    
        for cid in ids:
            try:
                crawl_data = CrawlData.query.get(cid)
                if not crawl_data:
                    stats['failed'] += 1
                    details.append({'id': cid, 'success': False, 'message': 'CrawlData不存在'})
                    continue
                url = crawl_data.source_url
                rule = match_rule_by_url(url)
                if not rule:
                    # 回退：根据来源名称模糊匹配站点
                    src_name = (crawl_data.source or '').strip()
                    if src_name:
                        rule = CrawlRule.query.filter(CrawlRule.site.ilike(f"%{src_name}%")).filter(CrawlRule.enabled == True).first()
                if not rule:
                    stats['failed'] += 1
                    details.append({'id': cid, 'success': False, 'message': '未匹配到规则'})
                    continue
    
                # 请求目标页面
                headers = {}
                try:
                    headers = json.loads(rule.request_headers or '{}')
                except Exception:
                    headers = {}
                try:
                    resp = requests.get(url, headers=headers, timeout=15)
                    resp.raise_for_status()
                except Exception as e:
                    stats['failed'] += 1
                    details.append({'id': cid, 'success': False, 'message': f'请求失败: {e}'})
                    continue
    
                title_text, content_text, used_title_xpath, used_content_xpath, updated_xpaths = parse_with_rule(url, rule, resp.text)
                if not title_text and not content_text:
                    # 使用 headless 渲染兜底，再尝试解析
                    rendered_html = fetch_rendered_html(url, headers)
                    if rendered_html:
                        t2, c2, tx2, cx2, upd2 = parse_with_rule(url, rule, rendered_html)
                        if t2 or c2:
                            title_text, content_text = t2, c2
                            if upd2:
                                used_title_xpath, used_content_xpath = tx2, cx2
                                updated_xpaths = True
                        else:
                            stats['failed'] += 1
                            details.append({'id': cid, 'success': False, 'message': '解析失败（含渲染）'})
                            continue
                    else:
                        stats['failed'] += 1
                        details.append({'id': cid, 'success': False, 'message': '解析失败（渲染未获取）'})
                        continue
    
                # 自动更新规则（若启发式生成了新的XPath）
                if updated_xpaths:
                    try:
                        rule.title_xpath = used_title_xpath
                        rule.content_xpath = used_content_xpath
                        db.session.add(rule)
                        db.session.commit()
                        stats['updated_rules'] += 1
                    except Exception as e:
                        db.session.rollback()
                        logger.error(f"更新规则失败: {e}")
    
                # 写入/更新深度采集数据
                if crawl_data.deep_crawl_data:
                    deep = crawl_data.deep_crawl_data
                    deep.full_content = content_text
                    deep.crawled_at = datetime.now()
                else:
                    deep = DeepCrawlData(
                        crawl_data_id=crawl_data.id,
                        full_content=content_text,
                        author='',
                        tags='[]',
                        crawled_at=datetime.now()
                    )
                    db.session.add(deep)
                # 更新标题到 CrawlData（可选）
                if title_text:
                    crawl_data.title = title_text
                crawl_data.deep_crawled = True
                db.session.commit()
    
                stats['success'] += 1
                details.append({'id': cid, 'success': True, 'title': title_text, 'content_len': len(content_text)})
            except Exception as e:
                logger.error(f"处理ID {cid} 失败: {e}")
                db.session.rollback()
                stats['failed'] += 1
                details.append({'id': cid, 'success': False, 'message': str(e)})
    
        return {'success': True, 'message': '详细采集完成', 'stats': stats, 'details': details}
    except Exception as e:
        logger.error(f"详细采集接口异常: {e}")
        return {'success': False, 'message': f'接口异常: {e}'}

@main_bp.route('/admin/api/deep_crawl_delete', methods=['POST'])
@admin_required
def api_deep_crawl_delete():
    """API: 删除选中的深度采集数据"""
    try:
        ids = request.form.getlist('ids[]', type=int)
        if not ids:
            return {'success': False, 'message': '请先选择要删除的记录'}

        deleted_count = 0
        for deep_id in ids:
            item = DeepCrawlData.query.get(deep_id)
            if not item:
                continue
            # 删除前重置关联基础数据的深度采集标记，便于后续重新深度采集
            if item.crawl_data:
                item.crawl_data.deep_crawled = False
            db.session.delete(item)
            deleted_count += 1

        db.session.commit()
        return {'success': True, 'message': f'成功删除{deleted_count}条深度采集记录'}
    except Exception as e:
        db.session.rollback()
        logger.error(f"删除深度采集数据失败: {str(e)}")
        return {'success': False, 'message': f'删除失败: {str(e)}'}