"""
验证码检测测试脚本 - 测试修复后的验证码检测逻辑
"""

import requests
from bs4 import BeautifulSoup
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def detect_captcha_improved(response: requests.Response) -> bool:
    """
    改进后的验证码检测逻辑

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


def test_captcha_detection():
    """测试验证码检测功能"""
    logger.info("=" * 60)
    logger.info("验证码检测测试")
    logger.info("=" * 60)

    # 测试用例1：正常的亚马逊商品页面（应该返回False）
    logger.info("\n测试用例1：正常的亚马逊商品页面")
    test_url_1 = "https://www.amazon.com/dp/B08N5WRWNW"  # 一个真实的商品页面

    try:
        response = requests.get(test_url_1, timeout=10)
        is_captcha = detect_captcha_improved(response)
        logger.info(f"URL: {test_url_1}")
        logger.info(f"状态码: {response.status_code}")
        logger.info(f"页面长度: {len(response.text)}")
        logger.info(f"检测结果: {'❌ 误报（检测为验证码）' if is_captcha else '✅ 正确（非验证码）'}")

        if is_captcha:
            logger.warning("⚠️  误报！这是一个正常页面，不应该被检测为验证码")
        else:
            logger.info("✅ 测试通过！")

    except Exception as e:
        logger.error(f"测试失败: {e}")

    # 测试用例2：亚马逊搜索页面（应该返回False）
    logger.info("\n测试用例2：亚马逊搜索页面")
    test_url_2 = "https://www.amazon.com/s?k=wireless+earbuds"

    try:
        response = requests.get(test_url_2, timeout=10)
        is_captcha = detect_captcha_improved(response)
        logger.info(f"URL: {test_url_2}")
        logger.info(f"状态码: {response.status_code}")
        logger.info(f"页面长度: {len(response.text)}")
        logger.info(f"检测结果: {'❌ 误报（检测为验证码）' if is_captcha else '✅ 正确（非验证码）'}")

        if is_captcha:
            logger.warning("⚠️  误报！这是一个正常页面，不应该被检测为验证码")
        else:
            logger.info("✅ 测试通过！")

    except Exception as e:
        logger.error(f"测试失败: {e}")

    logger.info("\n" + "=" * 60)
    logger.info("测试总结")
    logger.info("=" * 60)
    logger.info("\n改进说明：")
    logger.info("1. 先检查HTTP状态码（403、429等），再检测验证码")
    logger.info("2. 只在状态码为200时才进行验证码检测")
    logger.info("3. 使用更严格的验证码检测条件")
    logger.info("4. 避免因为页面中包含'captcha'等关键词而误报")
    logger.info("\n这样可以大大减少误报，提高爬虫的稳定性。")


if __name__ == '__main__':
    test_captcha_detection()