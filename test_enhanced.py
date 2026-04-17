"""
增强功能测试脚本 - 测试验证码检测、错误处理、代理支持等功能
"""

import sys
import config
from amazon_scraper import AmazonScraper
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_enhanced_features():
    """测试增强功能"""
    logger.info("=" * 60)
    logger.info("测试增强功能 - 验证码检测、错误处理、重试机制")
    logger.info("=" * 60)

    # 使用测试URL
    test_url = "https://www.amazon.com/s?k=wireless+earbuds&ref=nb_sb_noss"

    # 创建爬虫实例
    scraper = AmazonScraper(
        category_url=test_url,
        max_products=2,  # 只测试2个商品
        max_reviews=3    # 只测试3条评论
    )

    logger.info("\n配置信息：")
    logger.info(f"最小延迟: {config.MIN_DELAY}秒")
    logger.info(f"最大延迟: {config.MAX_DELAY}秒")
    logger.info(f"最大重试次数: {config.MAX_RETRIES}")
    logger.info(f"代理池数量: {len(config.PROXY_LIST)}")
    logger.info(f"Cookie文件: {config.COOKIE_FILE}")

    logger.info("\n开始测试...")

    # 抓取数据
    products = scraper.scrape_category()

    if products:
        logger.info("\n" + "=" * 60)
        logger.info("测试结果：")
        logger.info("=" * 60)

        # 显示统计信息
        stats = scraper.get_stats()
        logger.info(f"\n请求统计：")
        logger.info(f"  总请求数: {stats['total_requests']}")
        logger.info(f"  成功请求: {stats['successful_requests']}")
        logger.info(f"  失败请求: {stats['failed_requests']}")
        logger.info(f"  遇到验证码: {stats['captcha_encountered']} 次")
        logger.info(f"  重试次数: {stats['retry_count']}")

        if stats['total_requests'] > 0:
            success_rate = (stats['successful_requests'] / stats['total_requests']) * 100
            logger.info(f"  成功率: {success_rate:.2f}%")

        # 显示商品信息
        logger.info(f"\n商品信息（共 {len(products)} 个）：")
        for i, product in enumerate(products, 1):
            logger.info(f"\n商品 {i}:")
            logger.info(f"  标题: {product.get('title', 'N/A')[:50]}...")
            logger.info(f"  ASIN: {product.get('asin', 'N/A')}")
            logger.info(f"  价格: {product.get('price', 'N/A')}")
            logger.info(f"  评分: {product.get('rating', 'N/A')}")
            logger.info(f"  评论数: {product.get('review_count', 'N/A')}")
            logger.info(f"  属性数量: {len(product.get('attributes', {}))}")
            logger.info(f"  五点描述数量: {len(product.get('bullet_points', []))}")
            logger.info(f"  长描述长度: {len(product.get('description', ''))}")
            logger.info(f"  评论数量: {len(product.get('reviews', []))}")

        # 保存测试结果
        scraper.save_to_csv(products, 'test_enhanced_output.csv')
        logger.info("\n✅ 测试数据已保存到 test_enhanced_output.csv")

        # 评估结果
        logger.info("\n" + "=" * 60)
        logger.info("评估结果：")
        logger.info("=" * 60)

        if stats['failed_requests'] == 0:
            logger.info("✅ 所有请求都成功完成")
        elif stats['failed_requests'] < stats['total_requests'] * 0.2:
            logger.info("⚠️  少量请求失败，但在可接受范围内")
        else:
            logger.warning("❌ 大量请求失败，建议检查网络或配置")

        if stats['captcha_encountered'] > 0:
            logger.warning(f"⚠️  遇到 {stats['captcha_encountered']} 次验证码，建议：")
            logger.warning("   - 增加请求延迟")
            logger.warning("   - 使用代理池")
            logger.warning("   - 减少抓取频率")
        else:
            logger.info("✅ 未遇到验证码")

        if stats['retry_count'] > 0:
            logger.info(f"ℹ️  共进行了 {stats['retry_count']} 次重试，重试机制正常工作")
        else:
            logger.info("ℹ️  未触发重试，请求稳定性良好")

        logger.info("\n增强功能测试完成！")
        return True
    else:
        logger.error("❌ 测试失败：没有抓取到任何数据")
        return False


def main():
    """主函数"""
    logger.info("开始测试增强功能...")

    try:
        success = test_enhanced_features()

        if success:
            logger.info("\n" + "=" * 60)
            logger.info("所有测试通过！")
            logger.info("=" * 60)
            logger.info("\n下一步：")
            logger.info("1. 根据测试结果调整 config.py 中的参数")
            logger.info("2. 如需使用代理，配置 PROXY_LIST")
            logger.info("3. 运行 python amazon_scraper.py 开始正式抓取")
            logger.info("\n建议：")
            logger.info("- 初次使用建议先抓取10-20个商品测试")
            logger.info("- 观察统计信息，适当调整延迟参数")
            logger.info("- 避免在高峰期运行")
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
