"""
Amazon Product Scraper
抓取亚马逊某个类目下的商品信息，包含标题、商品属性、五点描述、长描述及评论
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from typing import List, Dict, Optional
from fake_useragent import UserAgent
import logging
import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('amazon_scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AmazonScraper:
    """亚马逊商品爬虫类"""

    def __init__(self, category_url: str, max_products: int = 50, max_reviews: int = 10):
        """
        初始化爬虫

        Args:
            category_url: 亚马逊类目页面URL
            max_products: 最大抓取商品数量
            max_reviews: 每个商品最大抓取评论数量
        """
        self.category_url = category_url
        self.max_products = max_products
        self.max_reviews = max_reviews
        self.ua = UserAgent()
        self.session = requests.Session()
        self.base_url = "https://www.amazon.com"

        # 代理池支持
        self.proxy_list = getattr(config, 'PROXY_LIST', [])
        self.current_proxy_index = 0
        self.use_proxy = len(self.proxy_list) > 0

        # Cookie持久化
        self.cookie_file = getattr(config, 'COOKIE_FILE', 'amazon_cookies.json')
        self._load_cookies()

        # 统计信息
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'captcha_encountered': 0,
            'retry_count': 0
        }

        # 设置请求头
        self.headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
        }

    def get_random_headers(self) -> Dict[str, str]:
        """获取随机请求头"""
        headers = self.headers.copy()
        headers['User-Agent'] = self.ua.random
        return headers

    def detect_captcha(self, response: requests.Response) -> bool:
        """
        检测是否遇到验证码页面（改进版，减少误报）

        Args:
            response: HTTP响应对象

        Returns:
            如果是验证码页面返回True
        """
        # 503状态码通常表示服务不可用，很可能是验证码
        if response.status_code == 503:
            return True

        # 对于200状态码，需要更严格的检测
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'lxml')

            # 检查页面标题 - 这是验证码页面的最明显特征
            title = soup.find('title')
            if title:
                title_text = title.get_text().lower()
                # 如果标题明确包含Amazon CAPTCHA相关内容
                if 'amazon' in title_text and ('captcha' in title_text or 'security measure' in title_text):
                    return True

            # 检查是否有验证码相关的强指示器
            strong_captcha_indicators = [
                'type the characters you see in this image',
                'enter the characters you see below',
                'solve this puzzle',
                'are you a robot',
                'sorry, we just need to make sure you\'re not a robot'
            ]

            response_text_lower = response.text.lower()
            for indicator in strong_captcha_indicators:
                if indicator in response_text_lower:
                    return True

            # 检查是否有验证码表单元素
            captcha_form = soup.find('form', {'action': lambda x: x and '/errors/validateCaptcha' in x})
            if captcha_form:
                return True

            # 检查是否有验证码图片
            captcha_img = soup.find('img', {'src': lambda x: x and 'captcha' in x.lower()})
            if captcha_img:
                return True

            # 检查页面是否明显缺少正常内容（这是验证码页面的特征）
            # 如果页面很短（< 5000字符）且包含captcha，很可能是验证码页面
            if len(response.text) < 5000 and 'captcha' in response_text_lower:
                return True

        return False

    def get_proxy(self) -> Optional[Dict[str, str]]:
        """
        获取下一个代理（轮询）

        Returns:
            代理字典或None
        """
        if not self.use_proxy or not self.proxy_list:
            return None

        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)

        return proxy

    def _load_cookies(self):
        """加载保存的Cookie"""
        try:
            import os
            import json

            if os.path.exists(self.cookie_file):
                with open(self.cookie_file, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                    for cookie in cookies:
                        self.session.cookies.set(cookie['name'], cookie['value'])
                logger.info(f"成功加载Cookie，共{len(cookies)}个")
        except Exception as e:
            logger.warning(f"加载Cookie失败: {e}")

    def _save_cookies(self):
        """保存Cookie到文件"""
        try:
            import json

            cookies = []
            for cookie in self.session.cookies:
                cookies.append({
                    'name': cookie.name,
                    'value': cookie.value,
                    'domain': cookie.domain,
                    'path': cookie.path
                })

            with open(self.cookie_file, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)
            logger.info(f"成功保存Cookie，共{len(cookies)}个")
        except Exception as e:
            logger.warning(f"保存Cookie失败: {e}")

    def get_stats(self) -> Dict[str, int]:
        """获取爬虫统计信息"""
        return self.stats.copy()

    def extract_category_info(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        从商品页面提取类目信息

        Args:
            soup: BeautifulSoup对象

        Returns:
            包含类目信息的字典
        """
        category_info = {
            'category_path': '',
            'category_name': '',
            'department': '',
            'subcategory': ''
        }

        try:
            # 尝试从面包屑导航中提取类目信息
            # 亚马逊的面包屑导航通常在 #wayfinding-breadcrumbs_feature_div
            breadcrumbs_div = soup.find('div', {'id': 'wayfinding-breadcrumbs_feature_div'})

            if breadcrumbs_div:
                # 查找所有的面包屑链接
                breadcrumb_links = breadcrumbs_div.find_all('a', {'class': 'a-link-normal'})

                if breadcrumb_links:
                    # 提取类目路径
                    category_names = [link.get_text(strip=True) for link in breadcrumb_links]
                    category_info['category_path'] = ' > '.join(category_names)

                    # 最后一个面包屑通常是当前类目
                    if category_names:
                        category_info['category_name'] = category_names[-1]

                    # 第一个面包屑通常是部门/大类
                    if len(category_names) > 0:
                        category_info['department'] = category_names[0]

                    # 倒数第二个通常是子类目
                    if len(category_names) > 1:
                        category_info['subcategory'] = category_names[-2]

            # 如果没有找到面包屑，尝试其他位置
            if not category_info['category_path']:
                # 尝试查找类目链接（通常在productTitle附近）
                title_element = soup.find('span', {'id': 'productTitle'})
                if title_element:
                    # 查找标题附近的类目信息
                    parent = title_element.find_parent('div')
                    if parent:
                        category_links = parent.find_all('a', {'class': 'a-link-normal'})
                        # 过滤掉明显的非类目链接
                        category_names = []
                        for link in category_links:
                            href = link.get('href', '')
                            text = link.get_text(strip=True)
                            # 类目链接通常包含 /b/ 或 /s?k= 路径
                            if ('/b/' in href or '/s?' in href) and text:
                                category_names.append(text)

                        if category_names:
                            category_info['category_path'] = ' > '.join(category_names)
                            category_info['category_name'] = category_names[-1] if category_names else ''
                            category_info['department'] = category_names[0] if category_names else ''

            # 从URL中提取类目信息（备用方案）
            if not category_info['category_path'] and hasattr(self, 'category_url'):
                # 尝试从搜索URL的查询参数中提取
                if '/s?' in self.category_url:
                    # 从搜索关键词推断类目
                    from urllib.parse import parse_qs, urlparse
                    parsed = urlparse(self.category_url)
                    params = parse_qs(parsed.query)
                    if 'k' in params:
                        search_term = params['k'][0]
                        if search_term:
                            category_info['category_name'] = search_term.replace('+', ' ').title()

        except Exception as e:
            logger.warning(f"提取类目信息时发生错误: {e}")

        return category_info

    def make_request(self, url: str, retries: int = 5) -> Optional[requests.Response]:
        """
        发送HTTP请求，带增强的重试机制和反爬检测

        Args:
            url: 请求URL
            retries: 重试次数

        Returns:
            Response对象，失败返回None
        """
        self.stats['total_requests'] += 1

        for attempt in range(retries):
            try:
                # 获取代理（如果有）
                proxy = self.get_proxy()

                # 计算延迟（指数退避）
                if attempt == 0:
                    delay = random.uniform(config.MIN_DELAY, config.MAX_DELAY)
                else:
                    # 指数退避：2^attempt秒，加上随机性
                    base_delay = min(2 ** attempt, 60)  # 最多60秒
                    delay = base_delay + random.uniform(0, 5)

                if attempt > 0:
                    logger.info(f"重试第 {attempt} 次，延迟 {delay:.2f} 秒...")
                    time.sleep(delay)
                    self.stats['retry_count'] += 1

                response = self.session.get(
                    url,
                    headers=self.get_random_headers(),
                    proxies=proxy,
                    timeout=getattr(config, 'REQUEST_TIMEOUT', 30)
                )

                # 先检查HTTP状态码，再检测验证码页面
                # 这样可以避免误报，提高准确性

                # 检查403 Forbidden
                if response.status_code == 403:
                    logger.warning(f"收到403 Forbidden (尝试 {attempt + 1}/{retries}): {url}")
                    if attempt < retries - 1:
                        if self.use_proxy:
                            self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
                            logger.info("切换代理重试")
                        time.sleep(random.uniform(30, 60))
                        continue
                    else:
                        logger.error("持续收到403，可能被IP封禁")
                        return None

                # 检查429 Too Many Requests
                elif response.status_code == 429:
                    logger.warning(f"收到429 Too Many Requests (尝试 {attempt + 1}/{retries}): {url}")
                    if attempt < retries - 1:
                        # 速率限制，需要更长的等待时间
                        wait_time = 60 + random.uniform(0, 30)
                        logger.info(f"等待 {wait_time:.2f} 秒后重试...")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error("持续收到429，速率限制")
                        return None

                # 如果状态码是200，再检测是否是验证码页面
                # （验证码页面可能返回200，但内容明显不同）
                elif response.status_code == 200:
                    if self.detect_captcha(response):
                        self.stats['captcha_encountered'] += 1
                        logger.warning(f"检测到验证码页面 (尝试 {attempt + 1}/{retries}): {url}")

                        if attempt < retries - 1:
                            # 如果有代理，切换代理
                            if self.use_proxy:
                                self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
                                logger.info("切换到下一个代理")

                            # 延长等待时间
                            time.sleep(random.uniform(30, 60))
                            continue
                        else:
                            logger.error("遇到验证码，已达到最大重试次数")
                            return None

                # 检查响应状态（处理其他HTTP错误）
                response.raise_for_status()

                # 保存Cookie
                self._save_cookies()

                # 随机延迟，避免被反爬
                if attempt == 0:
                    time.sleep(random.uniform(config.MIN_DELAY, config.MAX_DELAY))

                self.stats['successful_requests'] += 1

                # 记录成功请求（可选，用于调试）
                if config.VERBOSE_LOGGING:
                    logger.debug(f"请求成功: {url} (状态码: {response.status_code}, 内容长度: {len(response.text)})")

                return response

            except requests.exceptions.Timeout:
                logger.error(f"请求超时 (尝试 {attempt + 1}/{retries}): {url}")
                if attempt < retries - 1:
                    continue

            except requests.exceptions.ProxyError:
                logger.error(f"代理错误 (尝试 {attempt + 1}/{retries}): {url}")
                if attempt < retries - 1:
                    # 切换到下一个代理
                    if self.use_proxy:
                        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
                    time.sleep(random.uniform(2, 5))
                    continue

            except requests.exceptions.RequestException as e:
                logger.error(f"请求失败 (尝试 {attempt + 1}/{retries}): {url}, 错误: {e}")
                if attempt < retries - 1:
                    time.sleep(random.uniform(2, 5))

        self.stats['failed_requests'] += 1
        return None

    def get_product_links_from_category(self) -> List[str]:
        """
        从类目页面获取商品链接

        Returns:
            商品URL列表
        """
        product_links = []
        page = 1

        logger.info(f"开始抓取类目商品链接: {self.category_url}")

        while len(product_links) < self.max_products:
            try:
                # 构建分页URL
                if page == 1:
                    url = self.category_url
                else:
                    url = f"{self.category_url}&page={page}"

                logger.info(f"正在抓取第 {page} 页...")

                response = self.make_request(url)
                if not response:
                    logger.warning(f"第 {page} 页请求失败，跳过")
                    break

                soup = BeautifulSoup(response.text, 'lxml')

                # 查找所有商品链接
                # 亚马逊商品链接通常在[data-component-type="s-search-result"]元素中
                product_elements = soup.find_all('div', {'data-component-type': 's-search-result'})

                if not product_elements:
                    logger.warning(f"第 {page} 页没有找到商品，可能到了最后一页")
                    break

                page_products = []
                for element in product_elements:
                    # 提取商品ASIN和链接
                    link_element = element.find('a', {'class': 'a-link-normal'})
                    if link_element and link_element.get('href'):
                        href = link_element.get('href')
                        if '/dp/' in href:
                            # 完整的URL处理
                            if href.startswith('/'):
                                product_url = self.base_url + href
                            else:
                                product_url = href

                            # 清理URL参数
                            product_url = product_url.split('?')[0]
                            page_products.append(product_url)

                if not page_products:
                    logger.warning(f"第 {page} 页没有提取到商品链接")
                    break

                product_links.extend(page_products)
                logger.info(f"第 {page} 页提取到 {len(page_products)} 个商品链接")

                # 达到目标数量则停止
                if len(product_links) >= self.max_products:
                    product_links = product_links[:self.max_products]
                    break

                page += 1

                # 避免请求过快
                time.sleep(random.uniform(2, 4))

            except Exception as e:
                logger.error(f"抓取第 {page} 页时发生错误: {e}")
                break

        logger.info(f"共获取到 {len(product_links)} 个商品链接")
        return product_links

    def extract_product_details(self, product_url: str) -> Dict[str, any]:
        """
        提取商品详情信息

        Args:
            product_url: 商品详情页URL

        Returns:
            包含商品信息的字典
        """
        logger.info(f"正在提取商品详情: {product_url}")

        response = self.make_request(product_url)
        if not response:
            return None

        soup = BeautifulSoup(response.text, 'lxml')

        product_data = {
            'product_url': product_url,
            'title': '',
            'asin': '',
            'price': '',
            'rating': '',
            'review_count': '',
            'category_path': '',        # 完整类目路径
            'category_name': '',        # 当前类目名称
            'department': '',           # 部门/大类
            'subcategory': '',          # 子类目
            'attributes': {},
            'bullet_points': [],
            'description': '',
            'reviews': []
        }

        try:
            # 提取标题
            title_element = soup.find('span', {'id': 'title'})
            if title_element:
                product_data['title'] = title_element.get_text(strip=True)

            # 提取ASIN
            asin_element = soup.find('input', {'name': 'ASIN'})
            if asin_element:
                product_data['asin'] = asin_element.get('value', '')
            else:
                # 从URL中提取ASIN
                if '/dp/' in product_url:
                    product_data['asin'] = product_url.split('/dp/')[1].split('/')[0]

            # 提取价格
            price_element = soup.find('span', {'id': 'tp_price_block_total_price_ww'})
            if price_element:
                product_data['price'] = price_element.get_text(strip=True)

            # 提取评分
            rating_element = soup.find('span', {'class': 'a-icon-alt'})
            if rating_element:
                rating_text = rating_element.get_text(strip=True)
                if 'out of 5 stars' in rating_text:
                    product_data['rating'] = rating_text.split(' out of')[0]

            # 提取评论数
            review_count_element = soup.find('span', {'id': 'acrCustomerReviewText'})
            if review_count_element:
                product_data['review_count'] = review_count_element.get_text(strip=True)

            # 提取类目信息（面包屑导航）
            product_data.update(self.extract_category_info(soup))

            # 提取商品属性
            product_features = soup.find('div', {'id': 'productOverview_hoc_view_div'})
            specs = {}

            if product_features:
                # 查找所有li标签
                items = product_features.find_all('li', role='listitem')

                for item in items:
                    # 获取标签名（在第一个div的span中）
                    label_div = item.find('div', class_='a-column a-span5')
                    if label_div:
                        label = label_div.get_text(strip=True)

                        # 获取值（在第二个div中）
                        value_div = item.find('div', class_='a-column a-span7 a-span-last')
                        if value_div:
                            # 值可能在span或a标签中
                            value_span = value_div.find('span', class_='a-size-base')
                            if value_span:
                                value = value_span.get_text(strip=True)
                            else:
                                # 如果有链接的情况
                                value = value_div.get_text(strip=True)

                            specs[label] = value
                product_data['attributes'] = specs

            # 提取五点描述
            bullet_points_container = soup.find('div', {'id': 'feature-bullets'})
            if bullet_points_container:
                bullet_points = bullet_points_container.find_all('span', {'class': 'a-list-item'})
                for bp in bullet_points:
                    text = bp.get_text(strip=True)
                    if text and not text.startswith('Next'):
                        product_data['bullet_points'].append(text)

            # 提取长描述
            description_element = soup.find('div', {'id': 'feature-bullets'})
            if description_element:
                paragraphs = description_element.find_all('p')
                if paragraphs:
                    product_data['description'] = '\n'.join([p.get_text(strip=True) for p in paragraphs])
                else:
                    product_data['description'] = description_element.get_text(strip=True)

            # 提取评论
            product_data['reviews'] = self.extract_reviews(product_url)

            logger.info(f"成功提取商品详情: {product_data['title']}")

        except Exception as e:
            logger.error(f"提取商品详情时发生错误: {e}")

        return product_data

    def extract_reviews(self, product_url: str) -> List[Dict[str, str]]:
        """
        提取商品评论

        Args:
            product_url: 商品详情页URL

        Returns:
            评论列表
        """
        reviews = []

        try:
            # 提取ASIN
            asin = ''
            if '/dp/' in product_url:
                asin = product_url.split('/dp/')[1].split('/')[0]

            if not asin:
                logger.warning("无法提取ASIN，跳过评论抓取")
                return reviews

            # 构建评论页面URL
            review_url = f"{self.base_url}/product-reviews/{asin}/ref=cm_cr_arp_d_paging_btm_next_{1}?pageNumber=1&reviewerType=all_reviews"

            page = 1
            while len(reviews) < self.max_reviews:
                try:
                    current_review_url = f"{self.base_url}/product-reviews/{asin}/ref=cm_cr_arp_d_paging_btm_next_{page}?pageNumber={page}&reviewerType=all_reviews"

                    logger.info(f"正在抓取评论第 {page} 页...")

                    response = self.make_request(current_review_url)
                    if not response:
                        break

                    soup = BeautifulSoup(response.text, 'lxml')

                    # 查找所有评论
                    review_elements = soup.find_all('div', {'data-hook': 'review'})

                    if not review_elements:
                        logger.info(f"第 {page} 页没有找到评论")
                        break

                    for review_element in review_elements:
                        if len(reviews) >= self.max_reviews:
                            break

                        review_data = {}

                        # 提取评论标题
                        title_element = review_element.find('a', {'data-hook': 'review-title'})
                        if title_element:
                            review_data['title'] = title_element.get_text(strip=True)
                        else:
                            review_data['title'] = ''

                        # 提取评分
                        rating_element = review_element.find('i', {'data-hook': 'review-star-rating'})
                        if rating_element:
                            rating_text = rating_element.get_text(strip=True)
                            review_data['rating'] = rating_text.split(' out of')[0] if 'out of' in rating_text else rating_text
                        else:
                            review_data['rating'] = ''

                        # 提取评论日期
                        date_element = review_element.find('span', {'data-hook': 'review-date'})
                        if date_element:
                            review_data['date'] = date_element.get_text(strip=True)
                        else:
                            review_data['date'] = ''

                        # 提取评论内容
                        body_element = review_element.find('span', {'data-hook': 'review-body'})
                        if body_element:
                            review_data['body'] = body_element.get_text(strip=True)
                        else:
                            review_data['body'] = ''

                        # 提取评论者
                        author_element = review_element.find('span', {'class': 'a-profile-name'})
                        if author_element:
                            review_data['author'] = author_element.get_text(strip=True)
                        else:
                            review_data['author'] = ''

                        # 提取有帮助数量
                        helpful_element = review_element.find('span', {'data-hook': 'helpful-vote-statement'})
                        if helpful_element:
                            review_data['helpful'] = helpful_element.get_text(strip=True)
                        else:
                            review_data['helpful'] = ''

                        reviews.append(review_data)

                    logger.info(f"第 {page} 页提取到 {len(review_elements)} 条评论")

                    # 检查是否有下一页
                    next_button = soup.find('li', {'class': 'a-last'})
                    if not next_button or next_button.find('a') is None:
                        break

                    page += 1

                    # 避免请求过快
                    time.sleep(random.uniform(2, 4))

                except Exception as e:
                    logger.error(f"抓取评论第 {page} 页时发生错误: {e}")
                    break

        except Exception as e:
            logger.error(f"提取评论时发生错误: {e}")

        # 限制评论数量
        reviews = reviews[:self.max_reviews]

        logger.info(f"共提取到 {len(reviews)} 条评论")
        return reviews

    def scrape_category(self) -> List[Dict[str, any]]:
        """
        抓取整个类目的商品信息

        Returns:
            商品信息列表
        """
        logger.info("开始抓取类目商品信息...")

        # 获取商品链接
        product_links = self.get_product_links_from_category()

        if not product_links:
            logger.error("没有获取到任何商品链接")
            return []

        # 抓取每个商品的详细信息
        products = []
        for i, product_url in enumerate(product_links, 1):
            logger.info(f"正在处理第 {i}/{len(product_links)} 个商品...")

            product_data = self.extract_product_details(product_url)
            if product_data:
                products.append(product_data)

            # 避免请求过快
            if i < len(product_links):
                time.sleep(random.uniform(3, 6))

        logger.info(f"共抓取到 {len(products)} 个商品的详细信息")

        # 打印统计信息
        logger.info("=" * 50)
        logger.info("爬虫统计信息：")
        stats = self.get_stats()
        logger.info(f"总请求数: {stats['total_requests']}")
        logger.info(f"成功请求: {stats['successful_requests']}")
        logger.info(f"失败请求: {stats['failed_requests']}")
        logger.info(f"遇到验证码: {stats['captcha_encountered']} 次")
        logger.info(f"重试次数: {stats['retry_count']}")
        if stats['total_requests'] > 0:
            success_rate = (stats['successful_requests'] / stats['total_requests']) * 100
            logger.info(f"成功率: {success_rate:.2f}%")
        logger.info("=" * 50)

        return products

    def save_to_csv(self, products: List[Dict[str, any]], filename: str = 'amazon_products.csv'):
        """
        保存数据到CSV文件

        Args:
            products: 商品信息列表
            filename: 输出文件名
        """
        logger.info(f"正在保存数据到 {filename}...")

        try:
            # 准备数据
            rows = []
            for product in products:
                # 基础信息
                row = {
                    '产品URL': product.get('product_url', ''),
                    '标题': product.get('title', ''),
                    'ASIN': product.get('asin', ''),
                    '价格': product.get('price', ''),
                    '评分': product.get('rating', ''),
                    '评论数': product.get('review_count', ''),
                    '类目路径': product.get('category_path', ''),
                    '类目名称': product.get('category_name', ''),
                    '部门/大类': product.get('department', ''),
                    '子类目': product.get('subcategory', ''),
                    '商品属性': str(product.get('attributes', {})),
                    '五点描述': ' | '.join(product.get('bullet_points', [])),
                    '长描述': product.get('description', '')
                }

                # 添加评论信息
                reviews = product.get('reviews', [])
                for i, review in enumerate(reviews, 1):
                    row[f'评论{i}_标题'] = review.get('title', '')
                    row[f'评论{i}_评分'] = review.get('rating', '')
                    row[f'评论{i}_日期'] = review.get('date', '')
                    row[f'评论{i}_作者'] = review.get('author', '')
                    row[f'评论{i}_内容'] = review.get('body', '')
                    row[f'评论{i}_有用数'] = review.get('helpful', '')

                rows.append(row)

            # 创建DataFrame并保存
            df = pd.DataFrame(rows)
            df.to_csv(filename, index=False, encoding='utf-8-sig')

            logger.info(f"数据已成功保存到 {filename}")
            logger.info(f"共保存 {len(products)} 个商品的信息")

        except Exception as e:
            logger.error(f"保存CSV文件时发生错误: {e}")


def main():
    """主函数"""
    logger.info("=" * 50)
    logger.info("亚马逊商品爬虫启动")
    logger.info(f"类目URL: {config.CATEGORY_URL}")
    logger.info(f"最大商品数量: {config.MAX_PRODUCTS}")
    logger.info(f"每商品最大评论数: {config.MAX_REVIEWS}")
    logger.info("=" * 50)

    # 创建爬虫实例
    scraper = AmazonScraper(
        category_url=config.CATEGORY_URL,
        max_products=config.MAX_PRODUCTS,
        max_reviews=config.MAX_REVIEWS
    )

    # 抓取数据
    products = scraper.scrape_category()

    # 保存数据
    if products:
        scraper.save_to_csv(products, config.OUTPUT_FILENAME)
        logger.info("爬虫任务完成!")
    else:
        logger.error("没有抓取到任何数据")


if __name__ == '__main__':
    main()
