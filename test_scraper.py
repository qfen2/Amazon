"""
测试脚本 - 测试爬虫的基本功能
"""

import sys
import config
from amazon_scraper import AmazonScraper
import logging

# 配置简单的日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_single_product():
    """测试单个商品抓取"""
    logger.info("=" * 50)
    logger.info("测试模式：抓取单个商品")
    logger.info("=" * 50)

    # 使用一个简单的测试URL
    test_url = "https://www.amazon.com/s?k=wireless+earbuds&ref=nb_sb_noss"

    # 创建爬虫实例，只抓取1个商品
    scraper = AmazonScraper(
        category_url=test_url,
        max_products=1,
        max_reviews=3  # 只抓取3条评论
    )

    # 抓取数据
    products = scraper.scrape_category()

    # 显示结果
    if products:
        product = products[0]
        logger.info("\n" + "=" * 50)
        logger.info("抓取结果预览：")
        logger.info("=" * 50)
        logger.info(f"标题: {product.get('title', 'N/A')}")
        logger.info(f"ASIN: {product.get('asin', 'N/A')}")
        logger.info(f"价格: {product.get('price', 'N/A')}")
        logger.info(f"评分: {product.get('rating', 'N/A')}")
        logger.info(f"评论数: {product.get('review_count', 'N/A')}")
        logger.info(f"商品属性数量: {len(product.get('attributes', {}))}")
        logger.info(f"五点描述数量: {len(product.get('bullet_points', []))}")
        logger.info(f"长描述长度: {len(product.get('description', ''))}")
        logger.info(f"评论数量: {len(product.get('reviews', []))}")

        # 显示前3条五点描述
        bullet_points = product.get('bullet_points', [])
        if bullet_points:
            logger.info("\n五点描述（前3条）：")
            for i, bp in enumerate(bullet_points[:3], 1):
                logger.info(f"  {i}. {bp}")

        # 显示评论预览
        reviews = product.get('reviews', [])
        if reviews:
            logger.info("\n评论预览：")
            for i, review in enumerate(reviews[:2], 1):
                logger.info(f"  评论{i}:")
                logger.info(f"    评分: {review.get('rating', 'N/A')}")
                logger.info(f"    标题: {review.get('title', 'N/A')[:50]}...")
                logger.info(f"    内容: {review.get('body', 'N/A')[:100]}...")

        # 保存测试结果
        scraper.save_to_csv(products, 'test_output.csv')
        logger.info("\n测试数据已保存到 test_output.csv")
        logger.info("✅ 测试成功！")
    else:
        logger.error("❌ 测试失败：没有抓取到任何数据")
        return False

    return True


def main():
    """主函数"""
    logger.info("开始测试爬虫...")

    try:
        success = test_single_product()

        if success:
            logger.info("\n" + "=" * 50)
            logger.info("所有测试通过！")
            logger.info("=" * 50)
            logger.info("\n下一步：")
            logger.info("1. 修改 config.py 文件中的配置参数")
            logger.info("2. 设置你想要抓取的类目URL")
            logger.info("3. 运行 python amazon_scraper.py 开始正式抓取")
            return 0
        else:
            logger.error("\n测试失败，请检查错误日志")
            return 1

    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())