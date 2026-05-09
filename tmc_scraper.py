#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IEEE Transactions on Mobile Computing (TMC) 论文爬取工具
爬取2023-2025年的论文信息
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import os
from urllib.parse import urljoin, quote
import re
from datetime import datetime


class TMCScraper:
    def __init__(self):
        self.base_url = "https://ieeexplore.ieee.org"
        self.journal_url = (
            "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=7755"
        )
        self.session = requests.Session()

        # 设置请求头，模拟浏览器
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
        )

        self.papers = []

    def get_paper_details(self, paper_url):
        """获取论文详细信息"""
        try:
            response = self.session.get(paper_url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            paper_info = {}

            # 标题
            title_elem = soup.find("h1", class_="document-title")
            paper_info["title"] = (
                title_elem.get_text(strip=True) if title_elem else "N/A"
            )

            # 作者
            authors = []
            author_elements = soup.find_all("span", class_="authors-info-name")
            for author in author_elements:
                authors.append(author.get_text(strip=True))
            paper_info["authors"] = ", ".join(authors)

            # 摘要
            abstract_elem = soup.find("div", class_="abstract-text")
            if abstract_elem:
                # 移除 "Abstract:" 前缀
                abstract_text = abstract_elem.get_text(strip=True)
                if abstract_text.startswith("Abstract:"):
                    abstract_text = abstract_text[9:].strip()
                paper_info["abstract"] = abstract_text
            else:
                paper_info["abstract"] = "N/A"

            # DOI
            doi_elem = soup.find("a", class_="stats-document-lh-action-downloadPdf_2")
            if not doi_elem:
                doi_elem = soup.find("div", class_="u-pb-1 doc-abstract-doi")
            paper_info["doi"] = doi_elem.get_text(strip=True) if doi_elem else "N/A"

            # 发表日期
            date_elem = soup.find("div", class_="doc-abstract-pubdate")
            if date_elem:
                date_text = date_elem.get_text(strip=True)
                # 提取日期信息
                date_match = re.search(r"(\d{1,2}\s+\w+\s+\d{4})", date_text)
                paper_info["publication_date"] = (
                    date_match.group(1) if date_match else date_text
                )
            else:
                paper_info["publication_date"] = "N/A"

            # 关键词
            keywords = []
            keyword_elements = soup.find_all("a", class_="doc-abstract-kwd")
            for keyword in keyword_elements:
                keywords.append(keyword.get_text(strip=True))
            paper_info["keywords"] = ", ".join(keywords)

            # 页数
            page_elem = soup.find("div", class_="doc-abstract-page")
            paper_info["pages"] = page_elem.get_text(strip=True) if page_elem else "N/A"

            # URL
            paper_info["url"] = paper_url

            return paper_info

        except Exception as e:
            print(f"获取论文详情时出错: {paper_url}, 错误: {e}")
            return None

    def search_papers_by_year(self, year):
        """按年份搜索论文"""
        print(f"正在搜索 {year} 年的论文...")

        # 构建搜索URL
        search_url = f"https://ieeexplore.ieee.org/search/searchresult.jsp"
        params = {
            "newsearch": "true",
            "queryText": f'("Publication Year":{year}) AND ("Publication Title":"IEEE Transactions on Mobile Computing")',
            "highlight": "true",
            "returnFacets": "ALL",
            "returnType": "SEARCH",
            "matchPubs": "true",
            "rowsPerPage": "100",  # 每页显示100篇
            "pageNumber": "1",
        }

        year_papers = []
        page = 1

        while True:
            params["pageNumber"] = str(page)

            try:
                response = self.session.get(search_url, params=params, timeout=15)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, "html.parser")

                # 查找论文链接
                paper_links = soup.find_all("h3", class_="result-item-title")

                if not paper_links:
                    print(f"第 {page} 页没有找到论文，搜索结束")
                    break

                print(f"正在处理第 {page} 页，找到 {len(paper_links)} 篇论文")

                for link_elem in paper_links:
                    link_tag = link_elem.find("a")
                    if link_tag and link_tag.get("href"):
                        paper_url = urljoin(self.base_url, link_tag.get("href"))
                        paper_title = link_tag.get_text(strip=True)

                        print(f"正在获取论文: {paper_title}")

                        # 获取论文详细信息
                        paper_info = self.get_paper_details(paper_url)
                        if paper_info:
                            paper_info["year"] = year
                            year_papers.append(paper_info)

                        # 添加延时避免被封IP
                        time.sleep(1)

                # 检查是否有下一页
                next_page_elem = soup.find("a", class_="next-btn")
                if not next_page_elem or "disabled" in next_page_elem.get("class", []):
                    break

                page += 1
                time.sleep(2)  # 页面间延时

            except Exception as e:
                print(f"搜索第 {page} 页时出错: {e}")
                break

        print(f"{year} 年共找到 {len(year_papers)} 篇论文")
        return year_papers

    def scrape_papers(self, years=[2023, 2024, 2025]):
        """爬取指定年份的论文"""
        print("开始爬取TMC期刊论文...")

        for year in years:
            year_papers = self.search_papers_by_year(year)
            self.papers.extend(year_papers)
            print(f"已完成 {year} 年论文爬取")
            time.sleep(3)  # 年份间延时

        print(f"爬取完成！总共获取 {len(self.papers)} 篇论文")
        return self.papers

    def save_to_csv(self, filename="tmc_papers.csv"):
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
            "pages",
            "doi",
            "url",
        ]

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.papers)

        print(f"论文数据已保存到 {filename}")

    def save_to_json(self, filename="tmc_papers.json"):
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
        print("TMC论文爬取结果摘要")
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

        # 显示前几篇论文的标题作为示例
        print("\n前5篇论文标题:")
        for i, paper in enumerate(self.papers[:5]):
            print(f"  {i + 1}. {paper.get('title', 'N/A')}")

        print("=" * 50)


def main():
    """主函数"""
    scraper = TMCScraper()

    # 爬取2023-2025年的论文
    papers = scraper.scrape_papers([2023, 2024, 2025])

    # 保存结果
    scraper.save_to_csv()
    scraper.save_to_json()

    # 打印摘要
    scraper.print_summary()


if __name__ == "__main__":
    main()
