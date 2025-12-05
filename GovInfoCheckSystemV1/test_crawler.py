#!/usr/bin/env python3
"""
测试凤凰网新闻爬虫功能
"""
import sys
import os
import logging
import unittest
import time

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.crawler import PhoenixNewsCrawler


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/test_crawler.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class TestPhoenixNewsCrawler(unittest.TestCase):
    """
    凤凰网新闻爬虫测试类
    """
    
    def setUp(self):
        """
        测试前的准备工作
        """
        self.crawler = PhoenixNewsCrawler()
        self.test_keyword = "科技"
        self.test_keyword_short = "AI"
        self.test_keyword_long = "人工智能在医疗领域的应用"
        
        logger.info("\n" + "="*60)
        logger.info("开始测试凤凰网新闻爬虫")
        logger.info("="*60)
    
    def tearDown(self):
        """
        测试后的清理工作
        """
        logger.info("\n" + "="*60)
        logger.info("爬虫测试结束")
        logger.info("="*60)
    
    def test_crawler_initialization(self):
        """
        测试爬虫初始化是否正常
        """
        logger.info("测试爬虫初始化...")
        self.assertIsNotNone(self.crawler)
        self.assertIsNotNone(self.crawler.session)
        logger.info("✓ 爬虫初始化测试通过")
    
    def test_crawl_with_normal_keyword(self):
        """
        测试使用普通关键词爬取新闻
        """
        logger.info(f"\n测试使用关键词 '{self.test_keyword}' 爬取新闻...")
        
        start_time = time.time()
        try:
            news_list = self.crawler.crawl(self.test_keyword, max_retries=2)
            end_time = time.time()
            
            self.assertIsInstance(news_list, list)
            logger.info(f"✓ 爬取成功，耗时 {end_time - start_time:.2f} 秒")
            logger.info(f"✓ 共获取 {len(news_list)} 条新闻")
            
            if news_list:
                # 验证新闻条目格式
                for i, news in enumerate(news_list[:3]):
                    self.assertIn('title', news)
                    self.assertIn('url', news)
                    self.assertIn('source', news)
                    logger.info(f"✓ 新闻 {i+1} 格式正确: {news['title']}")
                    
        except Exception as e:
            logger.error(f"✗ 爬取失败: {e}")
            self.fail(f"爬取测试失败: {e}")
    
    def test_crawl_with_short_keyword(self):
        """
        测试使用短关键词爬取新闻
        """
        logger.info(f"\n测试使用短关键词 '{self.test_keyword_short}' 爬取新闻...")
        
        try:
            news_list = self.crawler.crawl(self.test_keyword_short, max_retries=2)
            self.assertIsInstance(news_list, list)
            logger.info(f"✓ 使用短关键词爬取成功，共获取 {len(news_list)} 条新闻")
            
        except Exception as e:
            logger.error(f"✗ 使用短关键词爬取失败: {e}")
            self.fail(f"短关键词测试失败: {e}")
    
    def test_crawl_with_long_keyword(self):
        """
        测试使用长关键词爬取新闻
        """
        logger.info(f"\n测试使用长关键词 '{self.test_keyword_long}' 爬取新闻...")
        
        try:
            news_list = self.crawler.crawl(self.test_keyword_long, max_retries=2)
            self.assertIsInstance(news_list, list)
            logger.info(f"✓ 使用长关键词爬取成功，共获取 {len(news_list)} 条新闻")
            
        except Exception as e:
            logger.error(f"✗ 使用长关键词爬取失败: {e}")
            self.fail(f"长关键词测试失败: {e}")
    
    def test_news_item_structure(self):
        """
        测试新闻条目的结构是否完整
        """
        logger.info(f"\n测试新闻条目的结构是否完整...")
        
        try:
            news_list = self.crawler.crawl(self.test_keyword, max_retries=2)
            
            if not news_list:
                logger.warning("⚠ 未获取到新闻数据，跳过结构测试")
                return
            
            # 检查前5条新闻的结构
            required_fields = ['title', 'url', 'source', 'summary', 'cover', 'source_time']
            for i, news in enumerate(news_list[:5]):
                for field in required_fields:
                    self.assertIn(field, news, f"新闻 {i+1} 缺少字段 {field}")
                    
                # 检查必要字段是否有值
                self.assertTrue(news['title'].strip(), f"新闻 {i+1} 标题为空")
                self.assertTrue(news['url'].strip(), f"新闻 {i+1} URL为空")
                self.assertEqual(news['source'], '凤凰网', f"新闻 {i+1} 来源不正确")
                
            logger.info("✓ 新闻条目结构测试通过")
            
        except Exception as e:
            logger.error(f"✗ 新闻结构测试失败: {e}")
            self.fail(f"新闻结构测试失败: {e}")
    
    def test_crawl_performance(self):
        """
        测试爬虫性能
        """
        logger.info(f"\n测试爬虫性能...")
        
        start_time = time.time()
        try:
            news_list = self.crawler.crawl(self.test_keyword, max_retries=1)
            end_time = time.time()
            
            duration = end_time - start_time
            logger.info(f"✓ 性能测试完成，耗时 {duration:.2f} 秒")
            logger.info(f"✓ 获取 {len(news_list)} 条新闻")
            
            if news_list:
                speed = len(news_list) / duration
                logger.info(f"✓ 爬取速度: {speed:.2f} 条/秒")
                
            # 性能阈值：20秒内完成爬取
            self.assertLess(duration, 20, f"爬取耗时过长: {duration:.2f} 秒")
            
        except Exception as e:
            logger.error(f"✗ 性能测试失败: {e}")
            self.fail(f"性能测试失败: {e}")


if __name__ == '__main__':
    # 创建日志目录
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # 运行测试
    unittest.main(verbosity=2)
