#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IEEE Transactions on Mobile Computing 专用爬虫
专门爬取2023-2025年的所有论文
优化的搜索和过滤策略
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
    print("请运行: pip install selenium webdriver-manager")


class OptimizedTMCScraper:
    """优化的TMC期刊论文爬虫"""

    def __init__(self, headless=False):
        if not SELENIUM_AVAILABLE:
            raise ImportError("请先安装selenium和webdriver-manager")

        self.setup_driver(headless)
        self.papers = []
        self.target_years = [2023, 2024, 2025]

    def setup_driver(self, headless=False):
        """设置Chrome浏览器驱动"""
        print("正在初始化Chrome浏览器...")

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

        # 用户代理
        chrome_options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            self.wait = WebDriverWait(self.driver, 20)
            print("Chrome浏览器初始化成功！")
        except Exception as e:
            print(f"Chrome浏览器初始化失败: {e}")
            raise

    def search_year_papers(self, year):
        """搜索指定年份的论文"""
        print(f"\n{'=' * 60}")
        print(f"开始搜索 {year} 年的IEEE Transactions on Mobile Computing论文")
        print("=" * 60)

        papers = []

        # 使用期刊的精确搜索
        search_query = f'"IEEE Transactions on Mobile Computing" {year}'
        search_url = f"https://ieeexplore.ieee.org/search/searchresult.jsp?queryText={search_query}&highlight=true&returnFacets=ALL&returnType=SEARCH&matchPubs=true"

        print(f"搜索URL: {search_url}")

        try:
            self.driver.get(search_url)
            time.sleep(5)

            # 等待页面加载
            try:
                self.wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, ".List-results-items, .result-item")
                    )
                )
                print("搜索结果页面加载成功")
            except TimeoutException:
                print("搜索结果页面加载超时")
                return []

            # 获取搜索结果数量
            try:
                result_count_elem = self.driver.find_element(
                    By.CSS_SELECTOR, ".Dashboard-header h1, .result-list-header"
                )
                result_count_text = result_count_elem.text
                print(f"搜索结果信息: {result_count_text}")
            except:
                print("无法获取搜索结果数量信息")

            # 提取所有页面的论文
            page = 1
            max_pages = 20  # 限制最大页数

            while page <= max_pages:
                print(f"\n处理第 {page} 页...")

                # 提取当前页面的论文
                page_papers = self.extract_papers_from_current_page()

                if page_papers:
                    print(f"第 {page} 页找到 {len(page_papers)} 篇论文")
                    papers.extend(page_papers)

                    # 查找下一页按钮
                    if not self.go_to_next_page():
                        print("没有更多页面，搜索完成")
                        break

                    page += 1
                    time.sleep(3)  # 页面间等待
                else:
                    print(f"第 {page} 页没有找到论文")
                    break

            print(f"\n{year} 年搜索完成，共找到 {len(papers)} 篇论文")

        except Exception as e:
            print(f"搜索 {year} 年论文时出错: {e}")

        return papers

    def extract_papers_from_current_page(self):
        """提取当前页面的所有论文"""
        papers = []

        try:
            # 查找论文条目
            paper_selectors = [
                ".List-results-items .List-results-items-detail",
                ".result-item",
                ".search-result-item",
            ]

            paper_elements = []
            for selector in paper_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    paper_elements = elements
                    break

            if not paper_elements:
                print("  未找到论文元素")
                return []

            print(f"  找到 {len(paper_elements)} 个论文元素")

            for i, element in enumerate(paper_elements):
                try:
                    paper = self.extract_single_paper(element)
                    if paper and self.is_valid_tmc_paper(paper):
                        papers.append(paper)
                        print(
                            f"    ✓ 论文 {i + 1}: {paper.get('title', 'No title')[:60]}..."
                        )
                    else:
                        print(f"    ✗ 跳过 {i + 1}: 不符合条件")
                except Exception as e:
                    print(f"    ✗ 提取论文 {i + 1} 失败: {e}")
                    continue

        except Exception as e:
            print(f"  提取页面论文失败: {e}")

        return papers

    def extract_single_paper(self, element):
        """提取单个论文的信息"""
        paper = {}

        try:
            # 提取标题和链接
            title_selectors = [
                "h3 a",
                "h2 a",
                ".document-title a",
                "a[href*='/document/']",
                ".result-item-title a",
            ]

            for selector in title_selectors:
                try:
                    title_elem = element.find_element(By.CSS_SELECTOR, selector)
                    title = title_elem.text.strip()
                    if title:
                        paper["title"] = title
                        paper["url"] = title_elem.get_attribute("href")
                        break
                except NoSuchElementException:
                    continue

            # 提取作者
            author_selectors = [
                ".author",
                ".authors",
                ".author-info",
                ".List-results-items-detail-authors",
            ]

            for selector in author_selectors:
                try:
                    author_elem = element.find_element(By.CSS_SELECTOR, selector)
                    authors = author_elem.text.strip()
                    if authors:
                        paper["authors"] = authors
                        break
                except NoSuchElementException:
                    continue

            # 提取发表信息
            pub_selectors = [
                ".publication",
                ".pub-info",
                ".publication-title",
                ".List-results-items-detail-published-in",
                ".metadata",
            ]

            for selector in pub_selectors:
                try:
                    pub_elem = element.find_element(By.CSS_SELECTOR, selector)
                    pub_info = pub_elem.text.strip()
                    if pub_info:
                        paper["publication_info"] = pub_info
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
            print(f"      提取单个论文信息出错: {e}")
            return None

    def is_valid_tmc_paper(self, paper):
        """判断是否是有效的TMC论文"""
        if not paper or not paper.get("title"):
            return False

        # 获取所有文本内容
        all_text = " ".join(
            [
                paper.get("title", ""),
                paper.get("authors", ""),
                paper.get("publication_info", ""),
                paper.get("url", ""),
            ]
        ).lower()

        # 排除明显的非期刊文章
        exclude_keywords = [
            "conference",
            "workshop",
            "symposium",
            "proceedings",
            "icccn",
            "globecom",
            "icc",
            "wcnc",
            "infocom",
            "issre",
            "book",
            "chapter",
        ]

        # 检查排除关键词
        for keyword in exclude_keywords:
            if keyword in all_text:
                return False

        # 由于我们是通过搜索"IEEE Transactions on Mobile Computing"找到的
        # 而且已排除了会议等，剩下的应该都是期刊论文
        return True

    def go_to_next_page(self):
        """转到下一页"""
        try:
            # 查找下一页按钮的多种可能选择器
            next_selectors = [
                ".next-btn:not(.disabled)",
                "a[aria-label='Next']:not(.disabled)",
                "button[aria-label='Next']:not(.disabled)",
                ".pagination .next:not(.disabled)",
                "a[title='Next']:not(.disabled)",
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
                            button.click()
                            time.sleep(3)
                            return True
                except (NoSuchElementException, WebDriverException):
                    continue

            return False

        except Exception as e:
            print(f"    转到下一页失败: {e}")
            return False

    def get_paper_details(self, paper):
        """获取论文详细信息（摘要、关键词、DOI等）"""
        if not paper.get("url"):
            return paper

        try:
            print(f"      获取详细信息: {paper['title'][:50]}...")

            # 在新标签页打开论文页面
            original_window = self.driver.current_window_handle
            self.driver.execute_script("window.open('');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            self.driver.get(paper["url"])
            time.sleep(3)

            # 获取摘要
            abstract_selectors = [
                ".abstract-text",
                ".abstract",
                ".summary",
                ".u-mb-1.stats-abstract-text",
            ]

            for selector in abstract_selectors:
                try:
                    abstract_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    abstract = abstract_elem.text.strip()
                    if abstract and not abstract.lower().startswith("abstract"):
                        paper["abstract"] = abstract
                        break
                    elif abstract.lower().startswith("abstract"):
                        paper["abstract"] = abstract[8:].strip()
                        break
                except NoSuchElementException:
                    continue

            # 获取关键词
            keyword_selectors = ["a.doc-abstract-kwd", ".keywords a", ".index-terms a"]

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
            doi_selectors = [".doc-abstract-doi", ".doi"]

            for selector in doi_selectors:
                try:
                    doi_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    doi_text = doi_elem.text.strip()
                    if doi_text and (
                        "doi" in doi_text.lower() or doi_text.startswith("10.")
                    ):
                        paper["doi"] = doi_text
                        break
                except NoSuchElementException:
                    continue

            # 关闭当前标签页
            self.driver.close()
            self.driver.switch_to.window(original_window)
            time.sleep(1)

        except Exception as e:
            print(f"      获取详细信息失败: {e}")
            try:
                # 确保回到原窗口
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
            except Exception:
                pass

        return paper

    def scrape_all_years(self):
        """爬取所有目标年份的论文"""
        print("开始爬取IEEE Transactions on Mobile Computing期刊论文")
        print(f"目标年份: {self.target_years}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        all_papers = []

        try:
            for year in self.target_years:
                # 搜索该年份的论文
                year_papers = self.search_year_papers(year)

                if year_papers:
                    print(
                        f"\n开始获取 {year} 年 {len(year_papers)} 篇论文的详细信息..."
                    )

                    for i, paper in enumerate(year_papers):
                        paper["year"] = year
                        detailed_paper = self.get_paper_details(paper)
                        all_papers.append(detailed_paper)

                        print(f"    进度: {i + 1}/{len(year_papers)}")

                        # 每10篇论文保存一次进度
                        if (i + 1) % 10 == 0:
                            self.save_progress(all_papers, f"progress_{year}_{i + 1}")

                    print(f"{year} 年完成，获取 {len(year_papers)} 篇论文")
                else:
                    print(f"{year} 年未找到论文")

                # 年份间休息
                if year != self.target_years[-1]:
                    print("等待5秒后处理下一年...")
                    time.sleep(5)

        except KeyboardInterrupt:
            print("\n用户中断操作，保存已获取的数据...")
        except Exception as e:
            print(f"\n爬取过程出错: {e}")
        finally:
            self.close()

        self.papers = all_papers
        print(f"\n总计获取 {len(all_papers)} 篇论文")
        print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return all_papers

    def save_progress(self, papers, filename_suffix):
        """保存进度"""
        filename = f"tmc_papers_{filename_suffix}.json"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(papers, f, ensure_ascii=False, indent=2)
            print(f"        进度已保存到 {filename}")
        except Exception as e:
            print(f"        保存进度失败: {e}")

    def save_results(self):
        """保存最终结果"""
        if not self.papers:
            print("没有数据可保存")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 保存CSV
        csv_filename = f"tmc_papers_complete_{timestamp}.csv"
        self.save_to_csv(csv_filename)

        # 保存JSON
        json_filename = f"tmc_papers_complete_{timestamp}.json"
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
        print("IEEE Transactions on Mobile Computing 论文爬取报告")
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

        # 显示前3篇论文作为示例
        if self.papers:
            print("\n示例论文:")
            for i, paper in enumerate(self.papers[:3]):
                print(f"  {i + 1}. {paper.get('title', 'N/A')}")
                print(f"     作者: {paper.get('authors', 'N/A')[:60]}...")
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
    print("IEEE Transactions on Mobile Computing 专用论文爬虫")
    print("专门爬取2023-2025年的所有论文")
    print("-" * 60)

    if not SELENIUM_AVAILABLE:
        print("请先安装必要的库:")
        print("pip install selenium webdriver-manager")
        return

    # 配置选项
    headless_choice = input("是否使用无头模式？(y/n，默认n): ").strip().lower()
    headless = headless_choice in ["y", "yes"]

    scraper = None
    try:
        print("\n正在初始化爬虫...")
        scraper = OptimizedTMCScraper(headless=headless)

        print("\n开始爬取...")
        papers = scraper.scrape_all_years()

        if papers:
            print("\n正在保存结果...")
            scraper.save_results()
            print("\n✅ 爬取完成！")
        else:
            print("\n❌ 未获取到任何论文数据")

    except KeyboardInterrupt:
        print("\n🛑 程序被用户中断")
        if scraper and scraper.papers:
            print("正在保存已获取的数据...")
            scraper.save_results()
    except Exception as e:
        print(f"\n❌ 程序出错: {e}")
        if scraper and scraper.papers:
            print("正在保存已获取的数据...")
            scraper.save_results()
    finally:
        if scraper:
            scraper.close()


if __name__ == "__main__":
    main()
