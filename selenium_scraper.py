#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC论文爬取工具 - Selenium版本
使用浏览器自动化来爬取IEEE Xplore
"""

import time
import csv
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class TMCSeleniumScraper:
    def __init__(self, headless=False):
        """初始化爬虫"""
        self.setup_driver(headless)
        self.papers = []
        self.base_url = "https://ieeexplore.ieee.org"

    def setup_driver(self, headless=False):
        """设置Chrome浏览器选项"""
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")

        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 10)
        except Exception as e:
            print(f"Chrome WebDriver初始化失败: {e}")
            print("请确保已安装ChromeDriver并添加到PATH环境变量中")
            raise

    def search_papers_by_year(self, year):
        """搜索指定年份的论文"""
        print(f"正在搜索 {year} 年的论文...")

        try:
            # 访问IEEE Xplore搜索页面
            search_url = f"https://ieeexplore.ieee.org/search/searchresult.jsp?newsearch=true&queryText=(%22Publication%20Title%22:%22IEEE%20Transactions%20on%20Mobile%20Computing%22)%20AND%20(%22Publication%20Year%22:{year})"
            self.driver.get(search_url)

            # 等待页面加载
            time.sleep(3)

            papers = []
            page = 1

            while True:
                print(f"正在处理第 {page} 页...")

                # 等待搜索结果加载
                try:
                    self.wait.until(
                        EC.presence_of_element_located(
                            (By.CLASS_NAME, "List-results-items")
                        )
                    )
                except TimeoutException:
                    print("搜索结果加载超时，尝试其他方法...")
                    break

                # 获取当前页面的论文链接
                paper_elements = self.driver.find_elements(
                    By.CSS_SELECTOR, ".List-results-items h3 a"
                )

                if not paper_elements:
                    print("没有找到更多论文")
                    break

                # 收集论文链接
                page_papers = []
                for element in paper_elements:
                    try:
                        href = element.get_attribute("href")
                        title = element.text.strip()

                        if href and "/document/" in href and title:
                            page_papers.append(
                                {"title": title, "url": href, "year": year}
                            )
                    except Exception as e:
                        print(f"处理论文链接时出错: {e}")
                        continue

                papers.extend(page_papers)
                print(f"第 {page} 页找到 {len(page_papers)} 篇论文")

                # 查找下一页按钮
                try:
                    next_button = self.driver.find_element(
                        By.CSS_SELECTOR, "a.next-btn:not(.disabled)"
                    )
                    if next_button:
                        # 滚动到按钮位置
                        self.driver.execute_script(
                            "arguments[0].scrollIntoView();", next_button
                        )
                        time.sleep(1)
                        next_button.click()
                        time.sleep(3)
                        page += 1
                    else:
                        break
                except NoSuchElementException:
                    print("没有找到下一页按钮")
                    break

                # 安全限制：最多爬取10页
                if page > 10:
                    print("达到页面限制，停止搜索")
                    break

            print(f"{year} 年共找到 {len(papers)} 篇论文")
            return papers

        except Exception as e:
            print(f"搜索 {year} 年论文时出错: {e}")
            return []

    def get_paper_details(self, paper_url):
        """获取论文详细信息"""
        try:
            self.driver.get(paper_url)
            time.sleep(2)

            paper_info = {}

            # 标题
            try:
                title_element = self.driver.find_element(
                    By.CSS_SELECTOR, "h1.document-title"
                )
                paper_info["title"] = title_element.text.strip()
            except NoSuchElementException:
                paper_info["title"] = "N/A"

            # 作者
            try:
                authors = []
                author_elements = self.driver.find_elements(
                    By.CSS_SELECTOR, "span.authors-info-name"
                )
                for author in author_elements:
                    authors.append(author.text.strip())
                paper_info["authors"] = ", ".join(authors)
            except NoSuchElementException:
                paper_info["authors"] = "N/A"

            # 摘要
            try:
                abstract_element = self.driver.find_element(
                    By.CSS_SELECTOR, ".abstract-text"
                )
                abstract_text = abstract_element.text.strip()
                if abstract_text.startswith("Abstract:"):
                    abstract_text = abstract_text[9:].strip()
                paper_info["abstract"] = abstract_text
            except NoSuchElementException:
                paper_info["abstract"] = "N/A"

            # 发表日期
            try:
                date_element = self.driver.find_element(
                    By.CSS_SELECTOR, ".doc-abstract-pubdate"
                )
                paper_info["publication_date"] = date_element.text.strip()
            except NoSuchElementException:
                paper_info["publication_date"] = "N/A"

            # 关键词
            try:
                keywords = []
                keyword_elements = self.driver.find_elements(
                    By.CSS_SELECTOR, "a.doc-abstract-kwd"
                )
                for keyword in keyword_elements:
                    keywords.append(keyword.text.strip())
                paper_info["keywords"] = ", ".join(keywords)
            except NoSuchElementException:
                paper_info["keywords"] = "N/A"

            # DOI
            try:
                doi_element = self.driver.find_element(
                    By.CSS_SELECTOR, ".doc-abstract-doi"
                )
                paper_info["doi"] = doi_element.text.strip()
            except NoSuchElementException:
                paper_info["doi"] = "N/A"

            # URL
            paper_info["url"] = paper_url

            return paper_info

        except Exception as e:
            print(f"获取论文详情时出错: {paper_url}, 错误: {e}")
            return None

    def scrape_papers(self, years=[2023, 2024, 2025]):
        """爬取指定年份的论文"""
        print("开始爬取TMC期刊论文...")

        try:
            for year in years:
                year_papers = self.search_papers_by_year(year)

                # 获取详细信息
                detailed_papers = []
                for i, paper in enumerate(year_papers):
                    print(f"正在获取第 {i + 1}/{len(year_papers)} 篇论文的详细信息...")

                    details = self.get_paper_details(paper["url"])
                    if details:
                        details["year"] = year
                        detailed_papers.append(details)
                    else:
                        # 如果获取详情失败，保存基本信息
                        paper.update(
                            {
                                "authors": "N/A",
                                "abstract": "N/A",
                                "publication_date": "N/A",
                                "keywords": "N/A",
                                "doi": "N/A",
                            }
                        )
                        detailed_papers.append(paper)

                    time.sleep(1)  # 延时避免被封IP

                self.papers.extend(detailed_papers)
                print(f"已完成 {year} 年论文爬取，获取 {len(detailed_papers)} 篇论文")
                time.sleep(3)  # 年份间延时

            print(f"爬取完成！总共获取 {len(self.papers)} 篇论文")
            return self.papers

        except Exception as e:
            print(f"爬取过程中出错: {e}")
            return self.papers

        finally:
            self.close()

    def save_to_csv(self, filename="tmc_papers_selenium.csv"):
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
        ]

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for paper in self.papers:
                row = {field: paper.get(field, "N/A") for field in fieldnames}
                writer.writerow(row)

        print(f"论文数据已保存到 {filename}")

    def save_to_json(self, filename="tmc_papers_selenium.json"):
        """保存为JSON文件"""
        if not self.papers:
            print("没有论文数据可保存")
            return

        with open(filename, "w", encoding="utf-8") as jsonfile:
            json.dump(self.papers, jsonfile, ensure_ascii=False, indent=2)

        print(f"论文数据已保存到 {filename}")

    def print_summary(self):
        """打印爬取结果摘要"""
        if not self.papers:
            print("没有论文数据")
            return

        print("\n" + "=" * 50)
        print("TMC论文爬取结果摘要 (Selenium版本)")
        print("=" * 50)

        # 按年份统计
        year_count = {}
        for paper in self.papers:
            year = paper.get("year", "Unknown")
            year_count[year] = year_count.get(year, 0) + 1

        print(f"总计论文数: {len(self.papers)}")
        print("\n按年份分布:")
        for year, count in sorted(year_count.items()):
            print(f"  {year}: {count} 篇")

        # 显示前几篇论文的标题
        print("\n前5篇论文标题:")
        for i, paper in enumerate(self.papers[:5]):
            print(f"  {i + 1}. {paper.get('title', 'N/A')}")

        print("=" * 50)

    def close(self):
        """关闭浏览器"""
        if hasattr(self, "driver"):
            self.driver.quit()


def main():
    """主函数"""
    scraper = None
    try:
        # 创建爬虫实例（可以设置headless=True来隐藏浏览器窗口）
        scraper = TMCSeleniumScraper(headless=False)

        # 爬取2023-2025年的论文
        scraper.scrape_papers([2023, 2024, 2025])

        # 保存结果
        scraper.save_to_csv()
        scraper.save_to_json()

        # 打印摘要
        scraper.print_summary()

    except Exception as e:
        print(f"程序运行出错: {e}")

    finally:
        if scraper:
            scraper.close()


if __name__ == "__main__":
    main()
