@echo off
chcp 65001 >nul
echo ========================================
echo 增强功能测试
echo ========================================
echo.
echo 测试内容包括：
echo - 验证码检测
echo - HTTP错误处理
echo - 重试机制
echo - 统计信息
echo.
echo [开始测试]
python test_enhanced.py

echo.
echo ========================================
echo 测试完成！
echo ========================================
echo.
echo 查看结果文件：
echo - test_enhanced_output.csv (测试数据)
echo - amazon_scraper.log (运行日志)
echo.
pause