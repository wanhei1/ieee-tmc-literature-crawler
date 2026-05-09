# IEEE Transactions on Mobile Computing (TMC) 论文爬取工具

## 功能介绍

本工具提供了多种方式来爬取IEEE Transactions on Mobile Computing期刊2023-2025年的论文信息，包括：
- 论文标题
- 作者信息
- 摘要
- 发表日期
- 关键词
- 页数
- DOI
- 论文链接

## 爬虫版本

本项目包含以下几个版本的爬虫：

1. **tmc_scraper.py** - 完整版本，功能最全面
2. **simple_scraper.py** - 简化版本，更稳定
3. **selenium_scraper.py** - 使用浏览器自动化，适用于复杂页面
4. **test_scraper.py** - 测试版本，用于快速验证

## 安装依赖

在运行爬虫之前，请先安装所需的Python包：

```bash
pip install -r requirements.txt
```

**注意：** 如果使用selenium版本，还需要安装ChromeDriver：
1. 从 https://chromedriver.chromium.org/ 下载与您的Chrome浏览器版本匹配的ChromeDriver
2. 将ChromeDriver添加到系统PATH环境变量中

## 使用方法

### 方法1：使用批处理脚本（推荐）

**Windows批处理文件：**
```bash
run_scraper.bat
```

**PowerShell脚本：**
```powershell
.\run_scraper.ps1
```

### 方法2：直接运行Python脚本

**运行简化版本（推荐）：**
```bash
python simple_scraper.py
```

**运行完整版本：**
```bash
python tmc_scraper.py
```

**运行Selenium版本：**
```bash
python selenium_scraper.py
```

**运行测试版本：**
```bash
python test_scraper.py
```

### 方法3：自定义年份

如果您想爬取特定年份的论文，可以修改对应脚本中的年份列表：

```python
# 在 main() 函数中修改这一行
scraper.scrape_papers([2023, 2024, 2025])  # 修改为您需要的年份
```

## 输出文件

程序会生成以下输出文件：
- `tmc_papers.csv` - CSV格式的论文数据
- `tmc_papers.json` - JSON格式的论文数据
- `tmc_papers_selenium.csv` / `tmc_papers_selenium.json` - Selenium版本的输出

## 版本选择建议

1. **首次使用推荐**：`simple_scraper.py`
   - 最稳定，代码简洁
   - 适合大多数情况

2. **需要更多功能**：`tmc_scraper.py`
   - 功能最全面
   - 包含更多错误处理

3. **网页复杂或JS渲染**：`selenium_scraper.py`
   - 使用真实浏览器渲染
   - 可以处理JavaScript内容
   - 需要安装ChromeDriver

4. **测试网络连接**：`test_scraper.py`
   - 快速验证网络连接和基本功能
   - 只获取少量数据用于测试

## 程序特点

1. **多种爬取策略**: 提供不同的爬取方法适应不同需求
2. **智能延时**: 程序内置了请求延时机制，避免被网站封IP
3. **错误处理**: 包含完善的异常处理，确保程序稳定运行
4. **详细日志**: 实时显示爬取进度和状态
5. **多格式输出**: 支持CSV和JSON两种格式的数据输出
6. **完整信息**: 爬取论文的详细信息，包括摘要、关键词等

## 注意事项

1. **网络连接**: 确保网络连接稳定，能够访问IEEE Xplore网站
2. **爬取时间**: 由于包含延时机制，完整爬取可能需要较长时间
3. **数据准确性**: 程序会尽力获取完整信息，但某些论文可能缺少部分字段
4. **使用限制**: 请遵守IEEE网站的使用条款，不要过度频繁请求
5. **Chrome浏览器**: 使用Selenium版本需要安装Chrome浏览器和ChromeDriver

## 故障排除

### 常见问题及解决方案

1. **网络连接问题**
   - 检查网络连接是否正常
   - 确认可以访问IEEE Xplore网站

2. **依赖包问题**
   - 运行 `pip install -r requirements.txt` 安装依赖
   - 确保Python版本为3.6或以上

3. **ChromeDriver问题**（仅Selenium版本）
   - 下载与Chrome版本匹配的ChromeDriver
   - 将ChromeDriver添加到PATH环境变量

4. **爬取结果为空**
   - 先运行 `test_scraper.py` 验证网络连接
   - 检查IEEE网站是否有反爬虫机制更新

## 数据字段说明

- **year**: 发表年份
- **title**: 论文标题
- **authors**: 作者列表（逗号分隔）
- **abstract**: 论文摘要
- **publication_date**: 发表日期
- **keywords**: 关键词（逗号分隔）
- **doi**: 数字对象标识符
- **url**: 论文链接

## 示例输出

程序运行后会显示类似以下的输出：

```
开始爬取TMC期刊论文...
正在搜索 2023 年的论文...
正在处理第 1 页，找到 50 篇论文
正在获取论文: A Novel Approach for Mobile Computing...
已完成 2023 年论文爬取
...
爬取完成！总共获取 300 篇论文
论文数据已保存到 tmc_papers.csv
论文数据已保存到 tmc_papers.json

==================================================
TMC论文爬取结果摘要
==================================================
总计论文数: 300

按年份分布:
  2023: 100 篇
  2024: 120 篇
  2025: 80 篇

前5篇论文标题:
  1. A Novel Approach for Mobile Computing...
  2. Enhanced Security in Mobile Networks...
  3. Efficient Data Processing for IoT...
  4. Machine Learning in Mobile Systems...
  5. Privacy-Preserving Mobile Computing...
==================================================
```

## 技术支持

如果遇到问题，请检查：
1. 网络连接是否正常
2. Python环境是否正确安装
3. 所有依赖包是否已安装
4. IEEE Xplore网站是否可以正常访问

## 免责声明

本工具仅供学术研究使用，请遵守IEEE网站的使用条款和相关法律法规。
