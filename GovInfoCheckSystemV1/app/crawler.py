import requests
import logging
import time
import random
import re
import json
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# 确保日志目录存在
os.makedirs('logs', exist_ok=True)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 设置 WebDriver Manager 使用国内镜像
os.environ['WDM_SSL_VERIFY'] = '0'
os.environ['WDM_CHROMEDRIVER_DOWNLOAD_URL'] = 'https://registry.npmmirror.com/-/binary/chromedriver'

# 全局 WebDriver Service，避免重复安装
# Make the service a singleton to avoid repeated installations
chrome_driver_service = None

def _init_service():
    global chrome_driver_service
    if chrome_driver_service is None:
        try:
            chrome_driver_service = Service(ChromeDriverManager().install())
        except Exception as e:
            logger.error(f"无法安装或启动 ChromeDriver: {e}")
            chrome_driver_service = None

class PhoenixNewsCrawler:
    """凤凰网新闻搜索爬虫"""
    
    def __init__(self):
        self.base_url = "https://so.ifeng.com/?q={}&c=1"
        self.headers = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "cache-control": "max-age=0",
            "connection": "keep-alive",
            "host": "so.ifeng.com",
            "sec-ch-ua": '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": "Windows",
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "same-site",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0"
        }
        # 添加会话管理，保持cookie
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # Selenium配置
        self.chrome_options = Options()
        self.chrome_options.add_argument('--headless')  # 无头模式
        self.chrome_options.add_argument('--no-sandbox')
        self.chrome_options.add_argument('--disable-dev-shm-usage')
        self.chrome_options.add_argument(f'user-agent={self.headers["user-agent"]}')
        
    def get_driver(self):
        """获取 WebDriver 实例"""
        _init_service()
        if not chrome_driver_service:
            raise RuntimeError("ChromeDriver 服务未初始化，无法创建浏览器实例。")
        return webdriver.Chrome(service=chrome_driver_service, options=self.chrome_options)

    def crawl(self, keyword, max_retries=3):
        """执行爬取任务
        
        Args:
            keyword: 搜索关键字
            max_retries: 最大重试次数
            
        Returns:
            list: 包含新闻数据的列表
        """
        logger.info(f"开始爬取关键词: {keyword}")
        
        url = self.base_url.format(requests.utils.quote(keyword))
        
        # 优先使用 HTTP 直连快速路径，解析成功则直接返回，减少 Selenium 启动带来的耗时
        try:
            time.sleep(random.uniform(0.5, 1.2))
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # 检查是否获取到有效内容
            if "抱歉，没有找到" in response.text or "您要找的页面去火星了" in response.text:
                logger.warning(f"关键词 '{keyword}' 在凤凰网搜索无结果。")
                return []

            news_list = self.parse_html(response.text)
            if news_list:
                logger.info(f"通过 HTTP 直连成功解析到 {len(news_list)} 条新闻。")
                return news_list
            else:
                logger.info("HTTP 直连解析失败，将切换到 Selenium 渲染。")
        except requests.RequestException as e:
            logger.warning(f"HTTP 请求失败: {e}，将切换到 Selenium 渲染。")

        # Selenium 渲染路径
        driver = None
        for attempt in range(max_retries):
            try:
                driver = self.get_driver()
                driver.get(url)
                
                # 等待页面加载完成，例如等待某个关键元素出现
                WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.news-stream-basic-news-item"))
                )
                
                html_content = driver.page_source
                news_list = self.parse_html(html_content)
                
                if news_list:
                    logger.info(f"通过 Selenium 成功解析到 {len(news_list)} 条新闻。")
                    return news_list
                else:
                    logger.warning(f"Selenium 渲染后未能解析到新闻，尝试次数 {attempt + 1}/{max_retries}")
                    
            except (TimeoutException, WebDriverException) as e:
                logger.error(f"Selenium 爬取异常 (尝试 {attempt + 1}/{max_retries}): {e}")
                time.sleep(2) # 等待一段时间后重试
            finally:
                if driver:
                    driver.quit()
        
        logger.error(f"关键词 '{keyword}' 经过 {max_retries} 次尝试后，仍无法通过 Selenium 爬取。")
        return []

    def parse_html(self, html_content):
        """解析HTML内容，提取新闻信息"""
        news_list = []
        
        try:
            # 使用BeautifulSoup解析HTML内容
            from bs4 import BeautifulSoup
            try:
                soup = BeautifulSoup(html_content, 'lxml')
            except Exception:
                soup = BeautifulSoup(html_content, 'html.parser')

            # 不做严格标题校验，直接进入解析
            container = soup
            items = []
        
            # 尝试多种方式查找新闻条目
            possible_selectors = [
                # 新发现的选择器
                ('div', {'class': 'news-stream-newsStream-news-item-infor'}),
                # 备选选择器
                ('div', {'class': 'index_list_PJhOL'}),
                ('div', {'class': 'searchList-item'}),
                ('li', {'class': 'searchList-item'}),
                ('div', {'class': 'news-item'}),
                ('div', {'class': 'item'}),
                ('div', {'class': 'article'})
            ]
            
            news_items_found = []
            
            # 遍历所有可能的选择器
            for tag, attrs in possible_selectors:
                items = soup.find_all(tag, attrs)
                if items:
                    logger.info(f"使用选择器 {tag}.{attrs.get('class', '')} 找到 {len(items)} 个元素")
                    news_items_found = items
                    break
            
            if not news_items_found:
                logger.warning("未找到任何新闻条目元素，尝试使用 allData 回退解析")
                # 直接回退到 allData 解析
                return self.parse_all_data(html_content)
            
            logger.info(f"找到 {len(news_items_found)} 条新闻项")
              
            for item in news_items_found:
                try:
                    # 提取标题和URL
                    title = ''
                    url = ''
                    
                    # 尝试多种方式查找标题和URL
                    title_elements = [
                        (item.find('h3'), 'h3'),
                        (item.find('h2'), 'h2'),
                        (item.find('a', href=True), '直接a标签'),
                        (item.find('div', class_=re.compile(r'title|name|headline')), '标题div')
                    ]
                    
                    for elem, desc in title_elements:
                        if not elem:
                            continue
                            
                        if elem.name == 'a' and elem.get('href'):
                            title = elem.get_text(strip=True)
                            url = elem.get('href')
                            logger.debug(f"从{desc}提取到标题和URL")
                            break
                        else:
                            a_tag = elem.find('a', href=True)
                            if a_tag:
                                title = a_tag.get_text(strip=True)
                                url = a_tag.get('href')
                                logger.debug(f"从{desc}内的a标签提取到标题和URL")
                                break
                            elif elem.get_text().strip():
                                title = elem.get_text(strip=True)
                                logger.debug(f"从{desc}提取到标题")
                                # 尝试找附近的a标签
                                nearby_a = elem.find_next('a', href=True)
                                if nearby_a:
                                    url = nearby_a.get('href')
                                    logger.debug(f"从附近a标签提取到URL")
                                    break
                    
                    if not title:
                        logger.warning("未找到标题")
                        continue
                    
                    if not url:
                        logger.warning(f"找到标题但未找到URL: {title}")
                        # 尝试从当前元素找href
                        if item.name == 'a' and item.get('href'):
                            url = item.get('href')
                            logger.debug(f"从当前a标签元素提取到URL")
                        else:
                            continue
                    
                    # 修复URL
                    if url.startswith('//'):
                        url = f'https:{url}'
                    elif url.startswith('/'):
                        url = f'https://so.ifeng.com{url}'
                    
                    # 提取摘要
                    summary = ''
                    summary_selectors = [
                        (item.find('p'), 'p标签'),
                        (item.find('div', class_=re.compile(r'summary|content|text|desc')), '摘要div'),
                        (item.find_next('div', class_=re.compile(r'summary|content|text|desc')), '附近摘要div'),
                        (item.find('span', class_=re.compile(r'summary|content|text|desc')), '摘要span')
                    ]
                    
                    for summary_elem, desc in summary_selectors:
                        if summary_elem and summary_elem.get_text(strip()):
                            summary = summary_elem.get_text(strip())
                            logger.debug(f"从{desc}提取到摘要")
                            break
                    
                    # 提取来源和时间
                    source_time = ''
                    source_time_selectors = [
                        (item.find('div', class_=re.compile(r'source|time|date|from')), '来源div'),
                        (item.find('span', class_=re.compile(r'source|time|date|from')), '来源span'),
                        (item.find('p', class_=re.compile(r'source|time|date|from')), '来源p'),
                        (item.find_next('div', class_=re.compile(r'source|time|date|from')), '附近来源div'),
                        (item.find_next('span', class_=re.compile(r'source|time|date|from')), '附近来源span')
                    ]
                    
                    for st_elem, desc in source_time_selectors:
                        if st_elem and st_elem.get_text(strip()):
                            source_time = st_elem.get_text(strip())
                            logger.debug(f"从{desc}提取到来源时间")
                            break
                    
                    # 提取封面图片
                    cover = ''
                    img_selectors = [
                        (item.find('img', src=True), '当前img'),
                        (item.find_next('img', src=True), '附近img'),
                        (item.find('div', class_=re.compile(r'cover|img|image')).find('img', src=True) if item.find('div', class_=re.compile(r'cover|img|image')) else None, '封面div内img')
                    ]
                    
                    for img_elem, desc in img_selectors:
                        if img_elem and img_elem.get('src'):
                            cover = img_elem.get('src')
                            # 修复图片URL
                            if cover.startswith('//'):
                                cover = f'https:{cover}'
                            logger.debug(f"从{desc}提取到封面图片")
                            break
                    
                    # 构建新闻字典
                    news_item = {
                        'title': title,
                        'url': url,
                        'summary': summary,
                        'source_time': source_time,
                        'cover': cover,
                        'source': '凤凰网'
                    }
                    
                    news_list.append(news_item)
                    logger.info(f"已提取新闻: {title}")
                    
                except Exception as e:
                    logger.error(f"解析单个新闻条目失败: {type(e).__name__} - {e}")
                    import traceback
                    traceback.print_exc()
                    continue
                
            return news_list
            
        except Exception as e:
            logger.error(f"解析HTML失败: {str(e)}")
            # 如果BeautifulSoup解析失败，尝试提取allData变量
            logger.info("尝试使用allData变量解析")
            return self.parse_all_data(html_content)
    
    def parse_all_data(self, html_content):
        """解析allData变量中的新闻数据（备用方法）
        
        Args:
            html_content: HTML内容字符串
            
        Returns:
            list: 包含新闻数据的列表
        """
        news_list = []
        
        # 提取allData变量内容
        all_data_match = re.search(r'var allData = (.*?);\s*var', html_content, re.DOTALL)
        if not all_data_match:
            all_data_match = re.search(r'var allData = (.*?);\s*</script>', html_content, re.DOTALL)
        
        if not all_data_match:
            logger.error("未找到allData变量")
            return news_list
        
        try:
            # 解析JSON数据
            all_data_str = all_data_match.group(1)
            all_data = json.loads(all_data_str)
            logger.info("成功解析allData")
        except json.JSONDecodeError as e:
            logger.error(f"解析allData JSON失败: {str(e)}")
            return news_list
        
        # 处理slideContent（如果存在）
        if 'slideContent' in all_data:
            logger.info(f"处理slideContent，共 {len(all_data['slideContent'])} 条")
            for item in all_data['slideContent']:
                # 只处理类型为web的内容（排除广告等）
                if item.get('type') != 'web':
                    continue
                
                news_data = {
                    'title': item.get('title', ''),
                    'summary': item.get('summary', ''),
                    'cover': item.get('thumbnail', '') or (item.get('thumbnails', {}).get('image', [{}])[0].get('url', '') if item.get('thumbnails') else ''),
                    'url': item.get('url', ''),
                    'source': item.get('source', '')
                }
                news_list.append(news_data)
        
        # 处理hourRank（如果存在）
        if 'hourRank' in all_data:
            logger.info(f"处理hourRank，共 {len(all_data['hourRank'])} 条")
            for item in all_data['hourRank']:
                news_data = {
                    'title': item.get('title', ''),
                    'summary': '',  # hourRank中没有摘要
                    'cover': '',  # hourRank中没有封面
                    'url': item.get('url', ''),
                    'source': ''  # hourRank中没有来源
                }
                news_list.append(news_data)
        
        # 处理todayRank（如果存在）
        if 'todayRank' in all_data:
            logger.info(f"处理todayRank，共 {len(all_data['todayRank'])} 条")
            for item in all_data['todayRank']:
                news_data = {
                    'title': item.get('title', ''),
                    'summary': '',  # todayRank中没有摘要
                    'cover': item.get('img', ''),
                    'url': item.get('url', ''),
                    'source': ''  # todayRank中没有来源
                }
                news_list.append(news_data)
        
        return news_list

# 如果直接运行此文件，进行测试
if __name__ == "__main__":
    crawler = PhoenixNewsCrawler()
    try:
        news = crawler.crawl("科技")
        for i, item in enumerate(news[:10]):
            print(f"\n新闻 {i+1}:")
            print(f"标题: {item['title']}")
            print(f"摘要: {item['summary']}")
            print(f"封面: {item['cover']}")
            print(f"URL: {item['url']}")
            print(f"来源: {item['source']}")
    except Exception as e:
        print(f"爬取失败: {str(e)}")

class BaiduNewsCrawler:
    """百度新闻搜索爬虫（基于网页搜索的新闻卡片）"""
    def __init__(self):
        # 使用用户提供的接口格式（关键参数：tn=news，word=关键词）
        self.base_url = (
            "https://www.baidu.com/s?rtt=1&bsst=1&cl=2&tn=news&rsv_dl=ns_pc&word={}"
        )
        # 请求头尽量贴近真实浏览器环境，避免被误判
        ua_pool = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.5845.97 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edg/142.0.0.0 Chrome/142.0.0.0 Safari/537.36"
        ]
        self.headers = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "accept-encoding": "gzip, deflate",
            "accept-language": "zh-CN,zh;q=0.9",
            "cache-control": "no-cache",
            "connection": "keep-alive",
            "host": "www.baidu.com",
            "pragma": "no-cache",
            "sec-ch-ua": '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "none",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1",
            "user-agent": random.choice(ua_pool),
            "referer": "https://www.baidu.com/"
        }
        # 维护会话，减少被动跳转
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.logger = logger

    def crawl(self, keyword: str, max_retries: int = 2):
        """执行爬取任务
        返回字段：title, summary, cover, url, source（固定为“百度新闻”）
        """
        self.logger.info(f"[Baidu] 开始爬取关键词: {keyword}")
        url = self.base_url.format(requests.utils.quote(keyword))

        last_error = None
        for attempt in range(max_retries):
            try:
                time.sleep(random.uniform(0.8, 2.0))
                self.logger.info(f"[Baidu] 第 {attempt+1}/{max_retries} 次请求: {url}")
                resp = self.session.get(url, timeout=15, allow_redirects=True)
                if resp.status_code != 200:
                    self.logger.warning(f"[Baidu] 非200状态码: {resp.status_code}")
                    last_error = Exception(f"HTTP {resp.status_code}")
                    continue

                # 尝试按UTF-8解码原始字节，避免编码不匹配导致乱码
                try:
                    html = resp.content.decode('utf-8', errors='ignore')
                except Exception:
                    resp.encoding = 'utf-8'
                    html = resp.text or ""
                # 保存HTML供调试
                try:
                    with open('logs/baidu_last.html', 'w', encoding='utf-8') as f:
                        f.write(html)
                    self.logger.info("[Baidu] 已保存最新HTML到 logs/baidu_last.html")
                except Exception as fe:
                    self.logger.warning(f"[Baidu] 保存HTML失败: {fe}")

                if "百度安全验证" in html or "wappass.baidu.com" in html:
                    self.logger.warning("[Baidu] 命中安全验证页面，返回空列表")
                    return []
                news_list = self.parse_html(html)
                if news_list:
                    self.logger.info(f"[Baidu] 成功解析 {len(news_list)} 条新闻")
                else:
                    self.logger.info("[Baidu] 未解析到新闻条目 (可查看 logs/baidu_last.html)")
                return news_list
            except Exception as e:
                last_error = e
                self.logger.error(f"[Baidu] 抓取失败: {type(e).__name__}: {e}")
                time.sleep(1 + attempt)
                continue
        if last_error:
            raise last_error
        return []

    def parse_html(self, html_content: str):
        """解析百度网页搜索新闻结果
        主要结构位于 #content_left 下的 result-op/c-container 模块，或普通 result c-container。
        """
        from bs4 import BeautifulSoup
        # 使用更健壮的解析器，优先 lxml，失败则回退到 html.parser
        try:
            soup = BeautifulSoup(html_content, 'lxml')
        except Exception:
            soup = BeautifulSoup(html_content, 'html.parser')

        # 不根据页面标题做严格拦截，避免误判导致0数据；异常页面由 crawl 方法的安全验证判断
        title_tag = soup.find('title')
        page_title = title_tag.get_text() if title_tag else ""
        if not page_title:
            self.logger.info("[Baidu] 页面无标题，继续尝试解析内容容器")

        container = soup.find('div', id='content_left') or soup
        items = []

        # 更稳健的候选集合构建：兼容 result-op、result、new-pmd、news-item 等结构
        def has_classes(tag, classes):
            tag_classes = tag.get('class') or []
            return all(c in tag_classes for c in classes)
        
        candidates = []
        # 典型的新闻卡片容器
        candidates += [d for d in container.find_all('div') if has_classes(d, ['result-op', 'c-container'])]
        candidates += [d for d in container.find_all('div') if has_classes(d, ['result', 'c-container'])]
        candidates += [d for d in container.find_all('div') if has_classes(d, ['result', 'c-container', 'new-pmd'])]
        candidates += [d for d in container.find_all('div') if has_classes(d, ['new-pmd', 'c-container'])]
        # 移动或旧版样式
        candidates += container.find_all('div', class_=re.compile(r'news-item|news-card'))
        
        # 如果候选为空，尝试以 h3.c-title 为锚点构造条目
        if not candidates:
            self.logger.info("未找到候选容器，尝试以 h3.c-title 为锚点解析")
            for h3 in container.find_all('h3', class_=re.compile(r'c-title')):
                try:
                    a = h3.find('a', href=True)
                    title = a.get_text(strip=True) if a else h3.get_text(strip=True)
                    url = (a['href'] if a else '')
                    if url and url.startswith('//'):
                        url = f'https:{url}'
                    # 摘要查找：同级或下级的摘要容器
                    summary = ''
                    parent = h3.parent if h3.parent else None
                    if parent:
                        summary_elem = (
                            parent.find('div', class_=re.compile(r'(c-summary|summary|desc|content|c-abstract)'))
                            or parent.find('p', class_=re.compile(r'(c-summary|summary|desc|content|c-abstract)'))
                            or parent.find('span', class_=re.compile(r'(c-summary|summary|desc|content|c-abstract)'))
                        )
                        if summary_elem:
                            summary = summary_elem.get_text(strip=True)
                    if title and url:
                        items.append({
                            'title': title,
                            'summary': summary,
                            'cover': '',
                            'url': url,
                            'source': '百度新闻'
                        })
                except Exception as e:
                    self.logger.error(f"[Baidu] 解析 h3.c-title 条目失败: {e}")
            return items
        
        for div in candidates:
            try:
                # URL 优先从 mu 属性获取（原始链接），否则取 h3>a 或第一个 a 的 href
                url = div.get('mu') or ''
                if not url:
                    h3a = div.find('h3', class_=re.compile(r'c-title')) or div.find('h3')
                    a = (h3a.find('a', href=True) if h3a else div.find('a', href=True))
                    if a:
                        url = a['href']
                if url and url.startswith('//'):
                    url = f'https:{url}'

                # 标题：优先 h3.c-title > a 文本，其次 h3>a，再次第一个 a 文本
                title = ''
                h3 = div.find('h3', class_=re.compile(r'c-title')) or div.find('h3')
                if h3 and h3.find('a'):
                    title = h3.find('a').get_text(strip=True)
                if not title:
                    a = div.find('a')
                    if a:
                        title = a.get_text(strip=True)

                # 摘要：常见 class 有 c-summary/summary/desc/content/c-abstract
                summary = ''
                summary_elem = (
                    div.find('div', class_=re.compile(r'(c-summary|summary|desc|content|c-abstract)'))
                    or div.find('p', class_=re.compile(r'(c-summary|summary|desc|content|c-abstract)'))
                    or div.find('span', class_=re.compile(r'(c-summary|summary|desc|content|c-abstract)'))
                )
                if summary_elem:
                    summary = summary_elem.get_text(strip=True)

                # 封面：任何 img[src]，若为 // 前缀则补 https
                cover = ''
                img = div.find('img', src=True)
                if img:
                    cover = img['src']
                    if cover.startswith('//'):
                        cover = f'https:{cover}'

                # 构建新闻数据
                if title and url:
                    items.append({
                        'title': title,
                        'summary': summary,
                        'cover': cover,
                        'url': url,
                        'source': '百度新闻'
                    })
            except Exception as e:
                self.logger.error(f"[Baidu] 解析条目失败: {e}")
                continue

        return items