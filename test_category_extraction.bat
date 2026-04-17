@echo off
chcp 65001 >nul
echo ========================================
echo 类目信息提取测试
echo ========================================
echo.
echo 测试内容包括：
echo - 类目路径提取
echo - 类目名称提取
echo - 部门/大类提取
echo - 子类目提取
echo.
echo [开始测试]
python test_category_extraction.py

echo.
echo ========================================
echo 测试完成！
echo ========================================
echo.
echo 查看结果文件：
echo - test_category_output.csv (包含类目信息)
echo - amazon_scraper.log (运行日志)
echo.
pause