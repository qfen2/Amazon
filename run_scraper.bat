@echo off
chcp 65001 >nul
echo ========================================
echo 亚马逊商品爬虫 - 快速启动
echo ========================================
echo.

echo [1/3] 检查依赖...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python
    pause
    exit /b 1
)

echo [2/3] 安装依赖包...
pip install -r requirements.txt

echo [3/3] 启动爬虫...
python amazon_scraper.py

echo.
echo ========================================
echo 爬虫运行完成！
echo ========================================
echo.
echo 查看结果文件：
echo - amazon_products.csv (商品数据)
echo - amazon_scraper.log (运行日志)
echo.
pause