# ChromeDriver 安装指南

## 简介
要使用 Selenium 爬取工具，需要先安装 ChromeDriver。这是一个用于控制 Chrome 浏览器的驱动程序。

## 方法一：自动下载安装（推荐）

使用 webdriver-manager 库自动下载和管理 ChromeDriver：

```bash
pip install webdriver-manager
```

如果选择这种方法，请将 `selenium_complete_scraper.py` 中的 driver 初始化代码修改为：

```python
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# 在 setup_driver 方法中替换
service = Service(ChromeDriverManager().install())
self.driver = webdriver.Chrome(service=service, options=chrome_options)
```

## 方法二：手动安装

### 1. 检查Chrome版本
1. 打开Chrome浏览器
2. 点击右上角的三个点 → 帮助 → 关于Google Chrome
3. 记下版本号（例如：120.0.6099.109）

### 2. 下载对应版本的ChromeDriver
访问：https://chromedriver.chromium.org/downloads
- 如果是 Chrome 115+，访问：https://googlechromelabs.github.io/chrome-for-testing/
- 选择与你的Chrome版本匹配的ChromeDriver
- 下载适合你操作系统的版本（Windows/Mac/Linux）

### 3. 安装ChromeDriver

#### Windows系统：
1. 解压下载的zip文件，得到 `chromedriver.exe`
2. 选择以下任一方法：
   
   **方法A：添加到PATH环境变量**
   - 将 `chromedriver.exe` 复制到一个固定目录，如 `C:\Tools\`
   - 右键"此电脑" → 属性 → 高级系统设置 → 环境变量
   - 在"系统变量"中找到"Path"，点击编辑
   - 添加ChromeDriver所在目录（如 `C:\Tools\`）
   - 确定保存，重启命令行
   
   **方法B：放在项目目录**
   - 将 `chromedriver.exe` 复制到Python脚本同一目录
   - 修改代码，指定驱动路径：
   ```python
   from selenium.webdriver.chrome.service import Service
   service = Service('./chromedriver.exe')
   self.driver = webdriver.Chrome(service=service, options=chrome_options)
   ```

#### Mac系统：
```bash
# 使用Homebrew安装
brew install chromedriver

# 或者手动安装
sudo mv chromedriver /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver
```

#### Linux系统：
```bash
# 下载并安装
wget https://chromedriver.storage.googleapis.com/版本号/chromedriver_linux64.zip
unzip chromedriver_linux64.zip
sudo mv chromedriver /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver
```

### 4. 验证安装
打开命令行，输入：
```bash
chromedriver --version
```
如果显示版本信息，说明安装成功。

## 常见问题

### 1. "chromedriver.exe executable needs to be in PATH"
- 解决方案：按照上述方法将ChromeDriver添加到PATH环境变量

### 2. "SessionNotCreatedException: session not created"
- 原因：ChromeDriver版本与Chrome浏览器版本不匹配
- 解决方案：下载匹配的ChromeDriver版本

### 3. 权限问题（Mac/Linux）
```bash
sudo chmod +x /path/to/chromedriver
```

### 4. 防病毒软件阻止
- 将ChromeDriver添加到防病毒软件的白名单

## 使用无头模式
如果不想看到浏览器窗口，可以使用无头模式：
- 在运行脚本时选择 "y" 启用无头模式
- 或者修改代码中的 `headless=True`

## 网络问题解决
如果遇到网络连接问题：
1. 检查网络连接
2. 尝试使用VPN
3. 增加等待时间（修改代码中的 `time.sleep()` 值）
4. 减少并发请求

## 运行脚本
安装完成后，运行：
```bash
python selenium_complete_scraper.py
```

根据提示选择是否使用无头模式，然后等待爬取完成。
