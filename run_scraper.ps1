Write-Host "开始安装依赖包..." -ForegroundColor Green
pip install -r requirements.txt

Write-Host ""
Write-Host "依赖包安装完成！" -ForegroundColor Green
Write-Host ""

Write-Host "开始运行TMC论文爬虫..." -ForegroundColor Yellow
python simple_scraper.py

Write-Host ""
Write-Host "爬虫运行完成！" -ForegroundColor Green
Write-Host "请检查生成的 tmc_papers.csv 和 tmc_papers.json 文件。" -ForegroundColor Cyan

Read-Host -Prompt "按任意键继续..."
