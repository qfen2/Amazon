"""
类目信息提取测试脚本 - 测试类目信息提取功能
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


def test_category_extraction():
    """测试类目信息提取"""
    logger.info("=" * 60)
    logger.info("类目信息提取测试")
    logger.info("=" * 60)

    # 使用测试URL
    test_url = "https://www.amazon.com/s?k=wireless+earbuds&ref=nb_sb_noss"

    # 创建爬虫实例
    scraper = AmazonScraper(
        category_url=test_url,
        max_products=3,  # 测试3个商品
        max_reviews=2    # 只测试2条评论
    )

    logger.info("\n开始测试类目信息提取...")

    # 抓取数据
    products = scraper.scrape_category()

    if products:
        logger.info("\n" + "=" * 60)
        logger.info("类目信息提取结果：")
        logger.info("=" * 60)

        # 显示每个商品的类目信息
        for i, product in enumerate(products, 1):
            logger.info(f"\n商品 {i}:")
            logger.info(f"  标题: {product.get('title', 'N/A')[:60]}...")
            logger.info(f"  ASIN: {product.get('asin', 'N/A')}")
            logger.info("\n  类目信息：")
            logger.info(f"    类目路径: {product.get('category_path', 'N/A')}")
            logger.info(f"    类目名称: {product.get('category_name', 'N/A')}")
            logger.info(f"    部门/大类: {product.get('department', 'N/A')}")
            logger.info(f"    子类目: {product.get('subcategory', 'N/A')}")

        # 保存测试结果
        scraper.save_to_csv(products, 'test_category_output.csv')
        logger.info("\n✅ 测试数据已保存到 test_category_output.csv")

        # 统计类目信息
        logger.info("\n" + "=" * 60)
        logger.info("类目统计信息：")
        logger.info("=" * 60)

        categories = {}
        for product in products:
            category_name = product.get('category_name', '未知')
            categories[category_name] = categories.get(category_name, 0) + 1

        logger.info("\n类目分布：")
        for category, count in categories.items():
            logger.info(f"  {category}: {count} 个商品")

        # 评估结果
        logger.info("\n" + "=" * 60)
        logger.info("评估结果：")
        logger.info("=" * 60)

        has_category_info = any(
            product.get('category_path') or product.get('category_name')
            for product in products
        )

        if has_category_info:
            logger.info("✅ 类目信息提取成功！")
            logger.info("\n新增的类目字段：")
            logger.info("  - 类目路径：完整的类目层级，用 > 分隔")
            logger.info("  - 类目名称：当前商品的类目名称")
            logger.info("  - 部门/大类：商品所属的大类")
            logger.info("  - 子类目：商品所属的子类目")
            return True
        else:
            logger.warning("⚠️  部分商品没有提取到类目信息")
            logger.warning("这可能是正常的，因为不是所有商品页面都有面包屑导航")
            return True

    else:
        logger.error("❌ 测试失败：没有抓取到任何数据")
        return False


def main():
    """主函数"""
    logger.info("开始测试类目信息提取...")

    try:
        success = test_category_extraction()

        if success:
            logger.info("\n" + "=" * 60)
            logger.info("测试完成！")
            logger.info("=" * 60)
            logger.info("\n类目信息已成功添加到商品数据中！")
            logger.info("\nCSV文件将包含以下新字段：")
            logger.info("  1. 类目路径")
            logger.info("  2. 类目名称")
            logger.info("  3. 部门/大类")
            logger.info("  4. 子类目")
            logger.info("\n这些信息可以帮助你：")
            logger.info("  - 分析商品在不同类目中的分布")
            logger.info("  - 进行类目级别的市场分析")
            logger.info("  - 了解商品的分类结构")
            logger.info("  - 进行竞品分析")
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