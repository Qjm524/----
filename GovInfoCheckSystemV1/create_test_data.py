from app import create_app, db
from app.models import Post, Comment
from datetime import datetime

app = create_app()

with app.app_context():
    # 创建一些测试帖子
    print("创建测试帖子...")
    
    test_posts = [
        {
            'title': '测试舆情1',
            'content': '这是第一条测试舆情内容，用于验证系统功能是否正常。',
            'source': '测试来源1',
            'url': 'http://example.com/test1',
            'author': '测试用户1',
            'publish_time': datetime.utcnow(),
            'status': 1
        },
        {
            'title': '测试舆情2',
            'content': '这是第二条测试舆情内容，用于验证系统功能是否正常。',
            'source': '测试来源2',
            'url': 'http://example.com/test2',
            'author': '测试用户2',
            'publish_time': datetime.utcnow(),
            'status': 0
        },
        {
            'title': '测试舆情3',
            'content': '这是第三条测试舆情内容，用于验证系统功能是否正常。',
            'source': '测试来源3',
            'url': 'http://example.com/test3',
            'author': '测试用户3',
            'publish_time': datetime.utcnow(),
            'status': 1
        }
    ]
    
    for post_data in test_posts:
        post = Post(**post_data)
        db.session.add(post)
    
    db.session.commit()
    
    print("测试帖子创建完成！")
    
    # 检查创建的帖子
    posts = Post.query.all()
    print(f"\n数据库中现在有 {len(posts)} 条帖子:")
    for post in posts:
        print(f"ID: {post.id}, 标题: {post.title}, 状态: {'已审核' if post.status == 1 else '待审核'}")
