#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试IEEE Xplore翻页功能
只爬取2025年的前几页数据用于测试
"""

import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager


class PaginationTester:
    def __init__(self, headless=True):
        self.setup_driver(headless)
        self.wait = WebDriverWait(self.driver, 10)

    def setup_driver(self, headless):
        """设置Chrome驱动"""
        print("正在自动下载和配置ChromeDriver...")
        options = webdriver.ChromeOptions()

        if headless:
            options.add_argument("--headless")
            print("使用无头模式")

        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        print("Chrome WebDriver自动配置成功！")

    def test_pagination(self):
        """测试翻页功能"""
        print("开始测试翻页功能...")

        try:
            # 访问IEEE Xplore并搜索2025年的TMC论文
            search_url = 'https://ieeexplore.ieee.org/search/searchresult.jsp?queryText="IEEE Transactions on Mobile Computing" 2025'
            print(f"访问搜索页面: {search_url}")

            self.driver.get(search_url)
            time.sleep(5)

            # 等待搜索结果加载
            self.wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, ".result-item, .List-results-items")
                )
            )
            print("搜索结果加载完成")

            # 测试前3页
            for page in range(1, 4):
                print(f"\n=== 正在测试第 {page} 页 ===")

                # 获取当前页面的论文标题
                titles = self.get_current_page_titles()
                print(f"第 {page} 页找到 {len(titles)} 篇论文")

                if titles:
                    print("前3篇论文标题:")
                    for i, title in enumerate(titles[:3], 1):
                        print(f"  {i}. {title[:80]}...")

                # 如果不是最后一页，尝试翻页
                if page < 3:
                    current_url = self.driver.current_url
                    print(f"当前URL: {current_url}")

                    if self.go_to_next_page():
                        time.sleep(3)
                        new_url = self.driver.current_url
                        print(f"翻页后URL: {new_url}")

                        if new_url == current_url:
                            print("⚠️ 警告: URL没有变化，可能翻页失败")
                        else:
                            print("✅ URL已变化，翻页成功")
                    else:
                        print("❌ 翻页失败")
                        break

        except Exception as e:
            print(f"测试过程中出现错误: {e}")
        finally:
            self.driver.quit()
            print("浏览器已关闭")

    def get_current_page_titles(self):
        """获取当前页面的论文标题"""
        titles = []

        try:
            # 查找论文元素
            result_selectors = [
                ".result-item",
                ".List-results-items .List-results-items-detail",
                ".search-result-item",
            ]

            result_elements = []
            for selector in result_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    result_elements = elements
                    print(f"  使用选择器 '{selector}' 找到 {len(elements)} 个结果")
                    break

            # 提取标题
            for element in result_elements:
                try:
                    title_selectors = [
                        "h3 a",
                        "h2 a",
                        ".document-title a",
                        "a[href*='/document/']",
                    ]
                    for title_selector in title_selectors:
                        try:
                            title_elem = element.find_element(
                                By.CSS_SELECTOR, title_selector
                            )
                            title = title_elem.text.strip()
                            if title:
                                titles.append(title)
                                break
                        except NoSuchElementException:
                            continue
                except Exception as e:
                    continue

        except Exception as e:
            print(f"获取标题时出错: {e}")

        return titles

    def go_to_next_page(self):
        """尝试翻页"""
        try:
            print("  寻找下一页按钮...")

            # 各种可能的下一页按钮选择器
            next_selectors = [
                "a[aria-label='Next']:not(.disabled)",
                "button[aria-label='Next']:not(.disabled)",
                ".pagination .next:not(.disabled)",
                "a[title='Next']:not(.disabled)",
                ".next-btn:not(.disabled)",
                "li.next:not(.disabled) a",
            ]

            for selector in next_selectors:
                try:
                    buttons = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    print(f"    选择器 '{selector}' 找到 {len(buttons)} 个按钮")

                    for button in buttons:
                        if button.is_enabled() and button.is_displayed():
                            print(f"    找到可用的下一页按钮: {selector}")

                            # 滚动到按钮位置
                            self.driver.execute_script(
                                "arguments[0].scrollIntoView(true);", button
                            )
                            time.sleep(1)

                            # 点击按钮
                            self.driver.execute_script("arguments[0].click();", button)
                            print("    已点击下一页按钮")
                            return True

                except Exception as e:
                    print(f"    选择器 '{selector}' 出错: {e}")
                    continue

            print("    未找到可用的下一页按钮")
            return False

        except Exception as e:
            print(f"    翻页过程出错: {e}")
            return False


if __name__ == "__main__":
    print("IEEE Xplore翻页功能测试工具")
    print("=" * 50)

    # 询问是否使用无头模式
    headless_input = input("是否使用无头模式？(y/n，默认y): ").strip().lower()
    headless = headless_input != "n"

    tester = PaginationTester(headless=headless)
    tester.test_pagination()
