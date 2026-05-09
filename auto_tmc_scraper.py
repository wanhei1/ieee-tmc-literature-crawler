#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC期刊论文爬取工具 - 自动驱动版本
自动下载和管理ChromeDriver，无需手动安装
"""

import time
import csv
import json
import re
from datetime import datetime

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.common.exceptions import (
        TimeoutException,
        NoSuchElementException,
        WebDriverException,
    )
    from webdriver_manager.chrome import ChromeDriverManager

    SELENIUM_AVAILABLE = True
except ImportError as e:
    SELENIUM_AVAILABLE = False
    print(f"缺少必要的库: {e}")
    print("请安装: pip install selenium webdriver-manager")


class AutoTMCScraper:
    """使用自动驱动管理的TMC论文爬虫"""

    def __init__(self, headless=False):
        if not SELENIUM_AVAILABLE:
            raise ImportError("请先安装selenium和webdriver-manager")

        self.setup_driver(headless)
        self.papers = []
        self.target_years = [2023, 2024, 2025]
        self.base_url = "https://ieeexplore.ieee.org"

    def setup_driver(self, headless=False):
        """自动设置Chrome浏览器驱动"""
        print("正在自动下载和配置ChromeDriver...")

        chrome_options = Options()

        if headless:
            chrome_options.add_argument("--headless")
            print("使用无头模式")

        # 基本选项
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # 反检测选项
        chrome_options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        try:
            # 自动下载和安装ChromeDriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            self.wait = WebDriverWait(self.driver, 15)
            print("Chrome WebDriver自动配置成功！")
        except Exception as e:
            print(f"Chrome WebDriver配置失败: {e}")
            print("请检查网络连接或手动安装ChromeDriver")
            raise

    def access_ieee_xplore(self):
        """访问IEEE Xplore主页"""
        try:
            print("正在访问IEEE Xplore...")
            self.driver.get("https://ieeexplore.ieee.org")
            time.sleep(3)

            # 检查是否成功加载
            try:
                self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                print("IEEE Xplore加载成功")
                return True
            except TimeoutException:
                print("IEEE Xplore加载超时")
                return False

        except Exception as e:
            print(f"访问IEEE Xplore失败: {e}")
            return False

    def search_tmc_papers(self, year):
        """搜索TMC期刊指定年份的论文"""
        print(f"\n开始搜索 {year} 年的TMC论文...")

        try:
            # 构建搜索URL
            search_query = f'"IEEE Transactions on Mobile Computing" {year}'
            search_url = f"https://ieeexplore.ieee.org/search/searchresult.jsp?queryText={search_query}"

            print(f"访问搜索页面: {search_url}")
            self.driver.get(search_url)
            time.sleep(5)

            # 等待搜索结果加载
            try:
                self.wait.until(
                    EC.presence_of_element_located(
                        (
                            By.CSS_SELECTOR,
                            ".List-results-items, .result-item, .search-result",
                        )
                    )
                )
                print("搜索结果加载完成")

                # 获取所有页面的搜索结果
                all_papers = self.extract_all_pages_results()
                print(f"所有页面共提取到 {len(all_papers)} 个搜索结果")

                # 不进行过滤，直接返回所有论文
                print(f"返回所有 {len(all_papers)} 篇论文（已取消过滤）")
                return all_papers

            except TimeoutException:
                print("搜索结果加载超时")
                return []

        except Exception as e:
            print(f"搜索过程出错: {e}")
            return []

    def extract_search_results(self):
        """提取搜索结果页面的论文列表"""
        papers = []

        try:
            # 寻找搜索结果容器
            result_selectors = [
                ".List-results-items .List-results-items-detail",
                ".result-item",
                ".search-result-item",
                "[class*='result-item']",
            ]

            result_elements = []
            for selector in result_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    result_elements = elements
                    print(f"使用选择器 '{selector}' 找到 {len(elements)} 个结果")
                    break

            if not result_elements:
                print("未找到搜索结果元素")
                return []

            # 提取每个搜索结果的信息
            for i, element in enumerate(result_elements):
                try:
                    paper = self.extract_paper_from_element(element)
                    if paper:
                        papers.append(paper)
                        print(
                            f"  提取论文 {i + 1}: {paper.get('title', 'Unknown')[:50]}..."
                        )
                except Exception as e:
                    print(f"  提取第 {i + 1} 个结果失败: {e}")
                    continue

        except Exception as e:
            print(f"提取搜索结果失败: {e}")

        return papers

    def extract_all_pages_results(self):
        """提取所有页面的搜索结果"""
        all_papers = []
        page = 1
        max_pages = 50  # 设置最大页数限制，防止无限循环
        seen_titles = set()  # 用于检测重复论文
        consecutive_empty_pages = 0  # 连续空页面计数

        while page <= max_pages:
            print(f"  正在处理第 {page} 页...")

            # 提取当前页面的论文
            page_papers = self.extract_search_results()

            if page_papers:
                # 检查是否有新论文
                new_papers = []
                for paper in page_papers:
                    title = paper.get("title", "")
                    if title and title not in seen_titles:
                        seen_titles.add(title)
                        new_papers.append(paper)

                if new_papers:
                    all_papers.extend(new_papers)
                    print(
                        f"  第 {page} 页找到 {len(new_papers)} 篇新论文（总共 {len(page_papers)} 篇）"
                    )
                    consecutive_empty_pages = 0

                    # 尝试转到下一页
                    if self.go_to_next_page():
                        page += 1
                        time.sleep(3)  # 页面加载等待
                    else:
                        print("  没有更多页面，搜索完成")
                        break
                else:
                    print(f"  第 {page} 页没有找到新论文（全部重复），可能已到最后")
                    break
            else:
                consecutive_empty_pages += 1
                print(
                    f"  第 {page} 页没有找到论文，连续空页面: {consecutive_empty_pages}"
                )

                if consecutive_empty_pages >= 3:
                    print("  连续3页无结果，搜索结束")
                    break

                # 尝试继续下一页
                if self.go_to_next_page():
                    page += 1
                    time.sleep(3)
                else:
                    print("  无法继续翻页，搜索结束")
                    break

        print(f"  总共处理了 {page} 页，共找到 {len(all_papers)} 篇去重论文")
        return all_papers

    def go_to_next_page(self):
        """转到下一页"""
        try:
            # 记录当前页面URL以便检测是否真正翻页
            current_url = self.driver.current_url

            # 查找下一页按钮的各种可能选择器
            next_selectors = [
                ".next-btn:not(.disabled)",
                "a[aria-label='Next']:not(.disabled)",
                "button[aria-label='Next']:not(.disabled)",
                ".pagination .next:not(.disabled)",
                "a[title='Next']:not(.disabled)",
                ".pagination-next:not(.disabled)",
                "li.next:not(.disabled) a",
                ".pager-next:not(.disabled)",
            ]

            for selector in next_selectors:
                try:
                    next_buttons = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for button in next_buttons:
                        if button.is_enabled() and button.is_displayed():
                            # 滚动到按钮位置
                            self.driver.execute_script(
                                "arguments[0].scrollIntoView(true);", button
                            )
                            time.sleep(1)

                            # 点击下一页按钮
                            self.driver.execute_script("arguments[0].click();", button)
                            print("    已点击下一页按钮")

                            # 等待新页面加载
                            time.sleep(5)

                            # 检查URL是否变化或页面内容是否更新
                            new_url = self.driver.current_url
                            if new_url != current_url:
                                print(f"    页面URL已变化，翻页成功")
                                return True

                            # 如果URL没变化，检查页面内容是否加载
                            try:
                                self.wait.until(
                                    EC.presence_of_element_located(
                                        (
                                            By.CSS_SELECTOR,
                                            ".List-results-items, .result-item",
                                        )
                                    )
                                )
                                print("    页面内容已更新")
                                return True
                            except TimeoutException:
                                print("    页面加载超时，但可能已翻页")
                                return True  # 给翻页一个机会

                except (NoSuchElementException, WebDriverException) as e:
                    continue

            print("    未找到可用的下一页按钮")
            return False

        except Exception as e:
            print(f"    转到下一页失败: {e}")
            return False

    def extract_paper_from_element(self, element):
        """从单个搜索结果元素提取论文信息"""
        paper = {}

        try:
            # 提取标题和链接
            title_selectors = [
                "h3 a",
                "h2 a",
                ".document-title a",
                "a[href*='/document/']",
                ".result-item-title a",
                ".title a",
            ]

            for selector in title_selectors:
                try:
                    title_elem = element.find_element(By.CSS_SELECTOR, selector)
                    paper["title"] = title_elem.text.strip()
                    paper["url"] = title_elem.get_attribute("href")
                    break
                except NoSuchElementException:
                    continue

            # 提取作者
            author_selectors = [
                ".author",
                ".authors",
                ".author-info",
                ".metadata .author",
                "[class*='author']",
                ".List-results-items-detail-authors",
            ]

            for selector in author_selectors:
                try:
                    author_elem = element.find_element(By.CSS_SELECTOR, selector)
                    paper["authors"] = author_elem.text.strip()
                    break
                except NoSuchElementException:
                    continue

            # 提取发表信息
            pub_selectors = [
                ".publication",
                ".pub-info",
                ".publication-title",
                "[class*='publication']",
                ".metadata",
                ".List-results-items-detail-published-in",
            ]

            for selector in pub_selectors:
                try:
                    pub_elem = element.find_element(By.CSS_SELECTOR, selector)
                    paper["publication_info"] = pub_elem.text.strip()
                    break
                except NoSuchElementException:
                    continue

            # 提取年份
            text_content = element.text
            year_pattern = r"\b(202[3-5])\b"
            year_match = re.search(year_pattern, text_content)
            if year_match:
                paper["year"] = int(year_match.group(1))

            return paper if paper.get("title") else None

        except Exception as e:
            print(f"提取单个论文信息失败: {e}")
            return None

    def is_tmc_paper(self, paper):
        """判断论文是否属于TMC期刊（已取消过滤，直接返回True）"""
        return True  # 不再进行过滤，接受所有论文

    def get_paper_details(self, paper):
        """获取论文详细信息"""
        if not paper.get("url"):
            return paper

        try:
            print(f"    获取详细信息: {paper['title'][:40]}...")

            # 在新标签页打开
            original_window = self.driver.current_window_handle
            self.driver.execute_script(f"window.open('{paper['url']}', '_blank');")
            self.driver.switch_to.window(self.driver.window_handles[-1])

            time.sleep(3)

            # 获取摘要
            abstract_selectors = [
                ".abstract-text",
                ".abstract",
                ".summary",
                "[class*='abstract']",
                ".u-mb-1.stats-abstract-text",
            ]

            for selector in abstract_selectors:
                try:
                    abstract_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    abstract = abstract_elem.text.strip()
                    if abstract.lower().startswith("abstract"):
                        abstract = abstract[8:].strip()
                    paper["abstract"] = abstract
                    break
                except NoSuchElementException:
                    continue

            # 获取关键词
            keyword_selectors = [
                "a.doc-abstract-kwd",
                ".keywords a",
                "[class*='keyword'] a",
                ".index-terms a",
            ]

            keywords = []
            for selector in keyword_selectors:
                try:
                    keyword_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    keywords = [
                        elem.text.strip() for elem in keyword_elems if elem.text.strip()
                    ]
                    if keywords:
                        break
                except NoSuchElementException:
                    continue

            paper["keywords"] = ", ".join(keywords) if keywords else "N/A"

            # 获取DOI
            doi_selectors = [".doc-abstract-doi", ".doi", "[class*='doi']"]

            for selector in doi_selectors:
                try:
                    doi_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    doi_text = doi_elem.text.strip()
                    if "doi" in doi_text.lower():
                        paper["doi"] = doi_text
                        break
                except NoSuchElementException:
                    continue

            # 关闭当前标签页，返回原窗口
            self.driver.close()
            self.driver.switch_to.window(original_window)
            time.sleep(1)

        except Exception as e:
            print(f"    获取详细信息失败: {e}")
            try:
                # 确保回到原窗口
                self.driver.switch_to.window(original_window)
            except Exception:
                pass

        return paper

    def scrape_all_years(self):
        """爬取所有目标年份的论文"""
        print("开始使用自动驱动管理器爬取TMC论文")
        print(f"目标年份: {self.target_years}")

        if not self.access_ieee_xplore():
            print("无法访问IEEE Xplore，爬取终止")
            return []

        all_papers = []

        try:
            for year in self.target_years:
                print(f"\n{'=' * 50}")
                print(f"处理 {year} 年")
                print("=" * 50)

                # 搜索该年份的论文
                year_papers = self.search_tmc_papers(year)

                if year_papers:
                    print(
                        f"\n开始获取 {year} 年 {len(year_papers)} 篇论文的详细信息..."
                    )

                    for i, paper in enumerate(year_papers):
                        paper["year"] = year
                        detailed_paper = self.get_paper_details(paper)
                        all_papers.append(detailed_paper)

                        print(f"    进度: {i + 1}/{len(year_papers)}")

                        # 每5篇论文休息一下
                        if (i + 1) % 5 == 0:
                            print("    休息2秒...")
                            time.sleep(2)

                    print(f"{year} 年完成，获取 {len(year_papers)} 篇论文")
                else:
                    print(f"{year} 年未找到论文")

                # 年份间休息
                if year != self.target_years[-1]:
                    print("等待5秒后处理下一年...")
                    time.sleep(5)

        except KeyboardInterrupt:
            print("\n用户中断操作")
        except Exception as e:
            print(f"\n爬取过程出错: {e}")
        finally:
            self.close()

        self.papers = all_papers
        print(f"\n总计获取 {len(all_papers)} 篇论文")

        return all_papers

    def save_results(self):
        """保存结果到文件"""
        if not self.papers:
            print("没有数据可保存")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 保存CSV
        csv_filename = f"tmc_papers_auto_{timestamp}.csv"
        self.save_to_csv(csv_filename)

        # 保存JSON
        json_filename = f"tmc_papers_auto_{timestamp}.json"
        self.save_to_json(json_filename)

        # 生成报告
        self.generate_report()

    def save_to_csv(self, filename):
        """保存为CSV文件"""
        fieldnames = [
            "year",
            "title",
            "authors",
            "abstract",
            "keywords",
            "doi",
            "url",
            "publication_info",
        ]

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for paper in self.papers:
                row = {}
                for field in fieldnames:
                    value = paper.get(field, "N/A")
                    if isinstance(value, str):
                        value = re.sub(r"\s+", " ", value).strip()
                    row[field] = value
                writer.writerow(row)

        print(f"CSV文件已保存: {filename}")

    def save_to_json(self, filename):
        """保存为JSON文件"""
        with open(filename, "w", encoding="utf-8") as jsonfile:
            json.dump(self.papers, jsonfile, ensure_ascii=False, indent=2)

        print(f"JSON文件已保存: {filename}")

    def generate_report(self):
        """生成详细报告"""
        print("\n" + "=" * 60)
        print("TMC论文爬取报告")
        print("=" * 60)

        if not self.papers:
            print("没有获取到论文数据")
            return

        # 统计信息
        year_stats = {}
        for paper in self.papers:
            year = paper.get("year", "Unknown")
            year_stats[year] = year_stats.get(year, 0) + 1

        print(f"总论文数: {len(self.papers)}")
        print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        print("\n按年份分布:")
        for year in sorted(year_stats.keys()):
            print(f"  {year}: {year_stats[year]} 篇")

        # 数据完整性统计
        complete_abstracts = sum(
            1 for p in self.papers if p.get("abstract") and p.get("abstract") != "N/A"
        )
        complete_keywords = sum(
            1 for p in self.papers if p.get("keywords") and p.get("keywords") != "N/A"
        )
        complete_dois = sum(
            1 for p in self.papers if p.get("doi") and p.get("doi") != "N/A"
        )

        print("\n数据完整性:")
        print(
            f"  有摘要: {complete_abstracts}/{len(self.papers)} ({complete_abstracts / len(self.papers) * 100:.1f}%)"
        )
        print(
            f"  有关键词: {complete_keywords}/{len(self.papers)} ({complete_keywords / len(self.papers) * 100:.1f}%)"
        )
        print(
            f"  有DOI: {complete_dois}/{len(self.papers)} ({complete_dois / len(self.papers) * 100:.1f}%)"
        )

        # 显示前5篇论文作为示例
        if self.papers:
            print("\n示例论文:")
            for i, paper in enumerate(self.papers[:5]):
                print(f"  {i + 1}. {paper.get('title', 'N/A')[:60]}...")
                print(f"     作者: {paper.get('authors', 'N/A')[:40]}...")
                print(f"     年份: {paper.get('year', 'N/A')}")
                print()

        print("=" * 60)

    def close(self):
        """关闭浏览器"""
        try:
            if hasattr(self, "driver"):
                self.driver.quit()
                print("浏览器已关闭")
        except Exception as e:
            print(f"关闭浏览器时出错: {e}")


def main():
    """主函数"""
    print("TMC期刊论文自动爬取工具")
    print("自动下载ChromeDriver，无需手动安装")
    print("-" * 40)

    if not SELENIUM_AVAILABLE:
        print("请先安装必要的库:")
        print("pip install selenium webdriver-manager")
        return

    # 配置选项
    headless_choice = input("是否使用无头模式？(y/n，默认n): ").strip().lower()
    headless = headless_choice in ["y", "yes"]

    scraper = None
    try:
        print("\n开始初始化...")
        scraper = AutoTMCScraper(headless=headless)

        print("\n开始爬取...")
        papers = scraper.scrape_all_years()

        if papers:
            print("\n开始保存结果...")
            scraper.save_results()
            print("\n爬取完成！")
        else:
            print("\n未获取到任何论文数据")

    except KeyboardInterrupt:
        print("\n程序被用户中断")
        if scraper and scraper.papers:
            print("保存已获取的数据...")
            scraper.save_results()
    except Exception as e:
        print(f"\n程序出错: {e}")
        if scraper and scraper.papers:
            print("保存已获取的数据...")
            scraper.save_results()
    finally:
        if scraper:
            scraper.close()


if __name__ == "__main__":
    main()
