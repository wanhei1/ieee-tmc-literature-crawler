@echo off
echo 开始安装依赖包...
pip install -r requirements.txt

echo.
echo 依赖包安装完成！
echo.

echo 开始运行TMC论文爬虫...
python tmc_scraper.py

echo.
echo 爬虫运行完成！
echo 请检查生成的 tmc_papers.csv 和 tmc_papers.json 文件。
pause
