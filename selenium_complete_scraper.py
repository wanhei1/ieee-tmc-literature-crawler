#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC期刊完整论文爬取工具 - Selenium版本
专门用于获取2023-2025年的所有论文
使用真实浏览器处理JavaScript内容
"""

import time
import csv
import json
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    WebDriverException,
)
# from selenium.webdriver.common.keys import Keys  # 未使用


class SeleniumTMCScraper:
    def __init__(self, headless=False):
        """初始化Selenium爬虫"""
        self.setup_driver(headless)
        self.papers = []
        self.target_years = [2023, 2024, 2025]
        self.base_url = "https://ieeexplore.ieee.org"

    def setup_driver(self, headless=False):
        """设置Chrome浏览器选项"""
        chrome_options = Options()

        if headless:
            chrome_options.add_argument("--headless")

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
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            self.wait = WebDriverWait(self.driver, 15)
            print("Chrome WebDriver初始化成功")
        except Exception as e:
            print(f"Chrome WebDriver初始化失败: {e}")
            print("请确保已安装ChromeDriver并添加到PATH环境变量中")
            print("下载地址: https://chromedriver.chromium.org/")
            raise

    def search_papers_by_year(self, year):
        """使用Selenium搜索指定年份的所有论文"""
        print(f"\n{'=' * 60}")
        print(f"开始搜索 {year} 年的TMC论文")
        print("=" * 60)

        all_papers = []

        # 多种搜索策略
        search_strategies = [
            {
                "name": "精确期刊名称搜索",
                "query": f'"IEEE Transactions on Mobile Computing" AND {year}',
                "filters": {"year": year},
            },
            {
                "name": "期刊缩写搜索",
                "query": f'TMC AND "mobile computing" AND {year}',
                "filters": {"year": year},
            },
            {
                "name": "主题关键词搜索",
                "query": f'"mobile computing" AND {year}',
                "filters": {
                    "year": year,
                    "publication": "IEEE Transactions on Mobile Computing",
                },
            },
        ]

        for strategy in search_strategies:
            print(f"\n尝试策略: {strategy['name']}")
            try:
                papers = self.execute_search_strategy(strategy)
                if papers:
                    print(f"策略成功，找到 {len(papers)} 篇论文")
                    all_papers.extend(papers)
                    break  # 找到结果就停止
                else:
                    print("策略未找到结果")
            except Exception as e:
                print(f"策略执行失败: {e}")
                continue

        # 去重
        unique_papers = self.remove_duplicates(all_papers)
        print(f"\n{year} 年去重后共 {len(unique_papers)} 篇论文")

        return unique_papers

    def execute_search_strategy(self, strategy):
        """执行具体的搜索策略"""
        papers = []

        try:
            # 访问IEEE Xplore搜索页面
            search_url = f"{self.base_url}/search/searchresult.jsp"
            self.driver.get(search_url)
            time.sleep(3)

            # 清除搜索框并输入查询
            search_box = self.wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[name='queryText']")
                )
            )
            search_box.clear()
            search_box.send_keys(strategy["query"])

            # 点击搜索按钮
            search_button = self.driver.find_element(
                By.CSS_SELECTOR, "button[type='submit'], input[type='submit']"
            )
            search_button.click()
            time.sleep(5)

            # 应用年份过滤器
            if "year" in strategy["filters"]:
                self.apply_year_filter(strategy["filters"]["year"])

            # 遍历所有搜索结果页面
            page = 1
            max_pages = 50  # 限制最大页数

            while page <= max_pages:
                print(f"  处理第 {page} 页...")

                # 等待搜索结果加载
                try:
                    self.wait.until(
                        EC.presence_of_element_located(
                            (By.CSS_SELECTOR, ".List-results-items, .result-item")
                        )
                    )
                except TimeoutException:
                    print(f"  第 {page} 页加载超时")
                    break

                # 提取当前页面的论文
                page_papers = self.extract_papers_from_page()

                if page_papers:
                    # 过滤TMC论文
                    tmc_papers = [p for p in page_papers if self.is_tmc_paper(p)]
                    papers.extend(tmc_papers)
                    print(
                        f"    找到 {len(page_papers)} 篇论文，其中 {len(tmc_papers)} 篇是TMC论文"
                    )

                    # 查找下一页按钮
                    if not self.go_to_next_page():
                        print("没有更多页面")
                        break

                    page += 1
                    time.sleep(2)
                else:
                    print(f"  第 {page} 页没有找到论文")
                    break

        except Exception as e:
            print(f"搜索策略执行出错: {e}")

        return papers

    def apply_year_filter(self, year):
        """应用年份过滤器"""
        try:
            # 查找年份过滤器
            year_filter_selectors = [
                f"input[value='{year}']",
                f"//label[contains(text(), '{year}')]",
                f"//div[@class='facet-item']//span[text()='{year}']",
            ]

            for selector in year_filter_selectors:
                try:
                    if selector.startswith("//"):
                        element = self.driver.find_element(By.XPATH, selector)
                    else:
                        element = self.driver.find_element(By.CSS_SELECTOR, selector)

                    element.click()
                    time.sleep(2)
                    print(f"    已应用年份过滤器: {year}")
                    return True
                except NoSuchElementException:
                    continue

            print(f"    未找到年份过滤器: {year}")
            return False

        except Exception as e:
            print(f"    应用年份过滤器失败: {e}")
            return False

    def extract_papers_from_page(self):
        """从当前页面提取论文信息"""
        papers = []

        try:
            # 查找论文元素
            paper_selectors = [
                ".List-results-items",
                ".result-item",
                ".search-result-item",
                "div[class*='result']",
            ]

            paper_elements = []
            for selector in paper_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    paper_elements = elements
                    break

            for element in paper_elements:
                try:
                    paper = self.extract_paper_info_from_element(element)
                    if paper:
                        papers.append(paper)
                except Exception as e:
                    print(f"      提取单个论文信息失败: {e}")
                    continue

        except Exception as e:
            print(f"    从页面提取论文失败: {e}")

        return papers

    def extract_paper_info_from_element(self, element):
        """从DOM元素提取论文信息"""
        paper = {}

        try:
            # 提取标题和链接
            title_selectors = [
                "h3 a",
                "h2 a",
                ".title a",
                "a[href*='/document/']",
                ".result-item-title a",
            ]

            for selector in title_selectors:
                try:
                    title_elem = element.find_element(By.CSS_SELECTOR, selector)
                    paper["title"] = title_elem.text.strip()
                    paper["url"] = title_elem.get_attribute("href")
                    break
                except NoSuchElementException:
                    continue

            # 提取作者信息
            author_selectors = [
                ".author",
                ".authors",
                ".author-info",
                ".metadata .author",
                "[class*='author']",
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
            ]

            for selector in pub_selectors:
                try:
                    pub_elem = element.find_element(By.CSS_SELECTOR, selector)
                    paper["publication_info"] = pub_elem.text.strip()
                    break
                except NoSuchElementException:
                    continue

            # 提取年份（如果页面中有显示）
            year_pattern = r"\b(202[3-5])\b"
            text_content = element.text
            year_match = re.search(year_pattern, text_content)
            if year_match:
                paper["year"] = int(year_match.group(1))

            return paper if paper.get("title") else None

        except Exception as e:
            print(f"        提取论文信息出错: {e}")
            return None

    def is_tmc_paper(self, paper):
        """判断是否是TMC期刊的论文"""
        if not paper:
            return False

        # 检查所有文本内容
        text_to_check = " ".join(
            [
                paper.get("title", ""),
                paper.get("authors", ""),
                paper.get("publication_info", ""),
                paper.get("url", ""),
            ]
        ).lower()

        # TMC相关关键词
        tmc_indicators = [
            "ieee transactions on mobile computing",
            "mobile computing",
            "tmc",
            "/document/",  # IEEE文档链接
        ]

        # 排除关键词
        exclude_keywords = ["conference", "workshop", "symposium"]

        # 检查是否包含TMC指标
        has_tmc_indicator = any(
            indicator in text_to_check for indicator in tmc_indicators
        )

        # 检查是否包含排除关键词
        has_exclude_keyword = any(
            keyword in text_to_check for keyword in exclude_keywords
        )

        return has_tmc_indicator and not has_exclude_keyword

    def go_to_next_page(self):
        """转到下一页"""
        try:
            # 查找下一页按钮
            next_selectors = [
                "a.next-btn:not(.disabled)",
                "a[aria-label='Next']",
                "button[aria-label='Next']",
                ".pagination .next:not(.disabled)",
                "a[title='Next']",
            ]

            for selector in next_selectors:
                try:
                    next_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if next_button.is_enabled() and next_button.is_displayed():
                        # 滚动到按钮位置
                        self.driver.execute_script(
                            "arguments[0].scrollIntoView();", next_button
                        )
                        time.sleep(1)
                        next_button.click()
                        time.sleep(3)
                        return True
                except (NoSuchElementException, WebDriverException):
                    continue

            return False

        except Exception as e:
            print(f"    转到下一页失败: {e}")
            return False

    def get_paper_details(self, paper):
        """获取论文的详细信息"""
        if not paper.get("url"):
            return paper

        try:
            print(f"      获取详细信息: {paper['title'][:50]}...")

            # 在新标签页中打开论文页面
            self.driver.execute_script("window.open('');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            self.driver.get(paper["url"])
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
                    if abstract.startswith("Abstract:"):
                        abstract = abstract[9:].strip()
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
                    if keyword_elems:
                        keywords = [elem.text.strip() for elem in keyword_elems]
                        break
                except NoSuchElementException:
                    continue

            paper["keywords"] = ", ".join(keywords) if keywords else "N/A"

            # 获取DOI
            doi_selectors = [
                ".doc-abstract-doi",
                ".doi",
                "[class*='doi']",
                ".stats-document-lh-action-downloadPdf_2",
            ]

            for selector in doi_selectors:
                try:
                    doi_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    doi_text = doi_elem.text.strip()
                    if "doi" in doi_text.lower() or doi_text.startswith("10."):
                        paper["doi"] = doi_text
                        break
                except NoSuchElementException:
                    continue

            # 获取发表日期
            date_selectors = [
                ".doc-abstract-pubdate",
                ".publication-date",
                "[class*='date']",
                ".u-pb-1.doc-abstract-pubdate",
            ]

            for selector in date_selectors:
                try:
                    date_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    paper["publication_date"] = date_elem.text.strip()
                    break
                except NoSuchElementException:
                    continue

            # 关闭当前标签页，返回搜索页面
            self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])
            time.sleep(1)

        except Exception as e:
            print(f"      获取详细信息失败: {e}")
            # 确保返回搜索页面
            try:
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                    self.driver.switch_to.window(self.driver.window_handles[0])
            except Exception:
                pass

        return paper

    def remove_duplicates(self, papers):
        """根据标题去重"""
        seen_titles = set()
        unique_papers = []

        for paper in papers:
            title = paper.get("title", "").strip().lower()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_papers.append(paper)

        return unique_papers

    def scrape_all_years(self):
        """爬取所有目标年份的论文"""
        print("开始使用Selenium爬取IEEE Transactions on Mobile Computing期刊论文")
        print(f"目标年份: {self.target_years}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        all_papers = []

        try:
            for year in self.target_years:
                print(f"\n开始爬取 {year} 年...")

                # 搜索论文
                year_papers = self.search_papers_by_year(year)

                if year_papers:
                    print(f"\n开始获取 {year} 年论文的详细信息...")
                    detailed_papers = []

                    for i, paper in enumerate(year_papers):
                        print(f"    进度: {i + 1}/{len(year_papers)}")

                        # 设置年份
                        paper["year"] = year

                        # 获取详细信息
                        detailed_paper = self.get_paper_details(paper)
                        detailed_papers.append(detailed_paper)

                        # 每处理10篇论文保存一次进度
                        if (i + 1) % 10 == 0:
                            self.save_progress(detailed_papers, year)

                    all_papers.extend(detailed_papers)
                    print(f"\n{year} 年完成，共获取 {len(detailed_papers)} 篇论文")
                else:
                    print(f"\n{year} 年未找到论文")

                # 年份间休息
                if year != self.target_years[-1]:
                    print("等待3秒后继续下一年...")
                    time.sleep(3)

        except KeyboardInterrupt:
            print("\n用户中断，保存已获取的数据...")
        except Exception as e:
            print(f"\n爬取过程出错: {e}")
        finally:
            self.close()

        self.papers = all_papers
        print(f"\n总计获取 {len(all_papers)} 篇论文")
        print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return all_papers

    def save_progress(self, papers, year):
        """保存进度"""
        filename = f"tmc_papers_{year}_selenium_progress.json"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(papers, f, ensure_ascii=False, indent=2)
            print(f"      进度已保存到 {filename}")
        except Exception as e:
            print(f"      保存进度失败: {e}")

    def save_to_csv(self, filename="tmc_papers_selenium_complete.csv"):
        """保存为CSV文件"""
        if not self.papers:
            print("没有论文数据可保存")
            return

        fieldnames = [
            "year",
            "title",
            "authors",
            "abstract",
            "publication_date",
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

        print(f"论文数据已保存到 {filename}")

    def save_to_json(self, filename="tmc_papers_selenium_complete.json"):
        """保存为JSON文件"""
        if not self.papers:
            print("没有论文数据可保存")
            return

        with open(filename, "w", encoding="utf-8") as jsonfile:
            json.dump(self.papers, jsonfile, ensure_ascii=False, indent=2)

        print(f"论文数据已保存到 {filename}")

    def generate_report(self):
        """生成爬取报告"""
        if not self.papers:
            print("没有论文数据")
            return

        print("\n" + "=" * 60)
        print("TMC论文爬取报告 (Selenium版本)")
        print("=" * 60)

        # 统计信息
        year_stats = {}
        for paper in self.papers:
            year = paper.get("year", "Unknown")
            year_stats[year] = year_stats.get(year, 0) + 1

        print(f"总计论文数: {len(self.papers)}")
        print(f"爬取完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        print("\n按年份分布:")
        for year in sorted(year_stats.keys()):
            print(f"  {year}: {year_stats[year]} 篇")

        # 数据质量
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
    print("TMC期刊完整论文爬取工具 (Selenium版本)")
    print("请确保已安装ChromeDriver")

    # 询问是否使用无头模式
    headless_choice = input("是否使用无头模式？(y/n，默认n): ").strip().lower()
    headless = headless_choice in ["y", "yes"]

    scraper = None
    try:
        scraper = SeleniumTMCScraper(headless=headless)

        # 开始爬取
        papers = scraper.scrape_all_years()

        if papers:
            # 保存结果
            scraper.save_to_csv()
            scraper.save_to_json()
            scraper.generate_report()
        else:
            print("未获取到任何论文数据")

    except KeyboardInterrupt:
        print("\n程序被用户中断")
        if scraper and scraper.papers:
            print("保存已获取的数据...")
            scraper.save_to_csv()
            scraper.save_to_json()
            scraper.generate_report()
    except Exception as e:
        print(f"程序运行出错: {e}")
        if scraper and scraper.papers:
            print("保存已获取的数据...")
            scraper.save_to_csv()
            scraper.save_to_json()
    finally:
        if scraper:
            scraper.close()


if __name__ == "__main__":
    main()
