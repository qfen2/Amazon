"""
爬虫配置文件
在这里修改爬虫参数
"""

# 亚马逊类目URL
# 示例URL格式：
# https://www.amazon.com/s?k=关键词&ref=nb_sb_noss
# https://www.amazon.com/s?k=wireless+earbuds&ref=nb_sb_noss
# https://www.amazon.com/s?k=python+books&ref=nb_sb_noss
CATEGORY_URL = "https://www.amazon.com/s?k=wireless+earbuds&ref=nb_sb_noss"

# 最大抓取商品数量
MAX_PRODUCTS = 50

# 每个商品最大抓取评论数量
MAX_REVIEWS = 10

# 输出文件名
OUTPUT_FILENAME = "amazon_products.csv"

# 请求延迟设置（秒）
MIN_DELAY = 3  # 最小延迟（增加以提高安全性）
MAX_DELAY = 8  # 最大延迟（增加以提高安全性）

# 请求重试次数
MAX_RETRIES = 5  # 增加重试次数

# 请求超时时间（秒）
REQUEST_TIMEOUT = 30

# 代理池配置（可选）
# 格式: {'http': 'http://proxy:port', 'https': 'https://proxy:port'}
# 留空则不使用代理
PROXY_LIST = [
    # {'http': 'http://proxy1.example.com:8080', 'https': 'https://proxy1.example.com:8080'},
    # {'http': 'http://proxy2.example.com:8080', 'https': 'https://proxy2.example.com:8080'},
]

# Cookie持久化文件名
COOKIE_FILE = "amazon_cookies.json"

# 是否启用详细日志
VERBOSE_LOGGING = True

# 是否在遇到验证码时暂停（True需要手动处理，False自动重试）
PAUSE_ON_CAPTCHA = False