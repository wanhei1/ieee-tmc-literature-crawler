#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC论文爬取工具 - 简化版本
专门用于爬取IEEE Transactions on Mobile Computing期刊论文
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import time
from urllib.parse import urljoin


class SimpleTMCScraper:
    def __init__(self):
        self.base_url = "https://ieeexplore.ieee.org"
        self.session = requests.Session()

        # 设置请求头，模拟浏览器
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Connection": "keep-alive",
            }
        )

        self.papers = []

    def search_papers_by_year(self, year, max_results=100):
        """按年份搜索论文"""
        print(f"正在搜索 {year} 年的论文...")

        # 使用不同的搜索策略
        search_queries = [
            f'"IEEE Transactions on Mobile Computing" AND "Publication Year": {year}',
            f"TMC AND {year}",
            f'"Mobile Computing" AND {year}',
        ]

        all_papers = []

        for query in search_queries:
            try:
                # 构建搜索URL
                search_url = "https://ieeexplore.ieee.org/search/searchresult.jsp"
                params = {
                    "newsearch": "true",
                    "queryText": query,
                    "highlight": "true",
                    "returnType": "SEARCH",
                    "matchPubs": "true",
                    "rowsPerPage": "25",
                    "pageNumber": "1",
                }

                print(f"尝试搜索查询: {query}")
                response = self.session.get(search_url, params=params, timeout=15)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, "html.parser")

                # 查找论文链接 - 使用不同的选择器
                paper_elements = soup.find_all("div", class_="List-results-items")

                if not paper_elements:
                    # 尝试其他选择器
                    paper_elements = soup.find_all("div", class_="result-item")

                if not paper_elements:
                    # 最后的备选方案
                    paper_elements = soup.find_all("h3")

                found_papers = []
                for elem in paper_elements:
                    try:
                        # 查找标题链接
                        link = elem.find("a")
                        if link and "href" in link.attrs:
                            href = link.get("href")
                            if "/document/" in str(href):  # 确保是论文链接
                                title = link.get_text(strip=True)
                                if title and len(title) > 10:  # 过滤太短的标题
                                    paper_url = urljoin(self.base_url, str(href))

                                    # 检查是否已存在
                                    if not any(
                                        p["url"] == paper_url for p in found_papers
                                    ):
                                        found_papers.append(
                                            {
                                                "title": title,
                                                "url": paper_url,
                                                "year": year,
                                            }
                                        )
                                        print(f"找到论文: {title}")
                    except Exception:
                        continue

                all_papers.extend(found_papers)

                if found_papers:
                    print(f"此查询找到 {len(found_papers)} 篇论文")
                    break  # 找到论文就停止尝试其他查询
                else:
                    print("此查询未找到论文，尝试下一个查询...")

                time.sleep(2)  # 查询间延时

            except Exception as e:
                print(f"搜索出错: {e}")
                continue

        # 去重
        unique_papers = []
        seen_urls = set()
        for paper in all_papers:
            if paper["url"] not in seen_urls:
                unique_papers.append(paper)
                seen_urls.add(paper["url"])

        print(f"{year} 年共找到 {len(unique_papers)} 篇论文")
        return unique_papers[:max_results]

    def get_paper_details(self, paper_url):
        """获取论文详细信息"""
        try:
            response = self.session.get(paper_url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            paper_info = {}

            # 标题
            title_selectors = ["h1.document-title", "h1", ".document-title", ".title"]

            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    paper_info["title"] = title_elem.get_text(strip=True)
                    break

            if "title" not in paper_info:
                paper_info["title"] = "N/A"

            # 作者
            authors = []
            author_selectors = [
                "span.authors-info-name",
                ".authors-info-name",
                ".author-name",
                ".author",
            ]

            for selector in author_selectors:
                author_elements = soup.select(selector)
                if author_elements:
                    for author in author_elements:
                        author_text = author.get_text(strip=True)
                        if author_text:
                            authors.append(author_text)
                    break

            paper_info["authors"] = ", ".join(authors) if authors else "N/A"

            # 发表日期
            date_selectors = [".doc-abstract-pubdate", ".publication-date", ".date"]

            for selector in date_selectors:
                date_elem = soup.select_one(selector)
                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    paper_info["publication_date"] = date_text
                    break

            if "publication_date" not in paper_info:
                paper_info["publication_date"] = "N/A"

            # 摘要
            abstract_selectors = [".abstract-text", ".abstract", ".summary"]

            for selector in abstract_selectors:
                abstract_elem = soup.select_one(selector)
                if abstract_elem:
                    abstract_text = abstract_elem.get_text(strip=True)
                    if abstract_text.startswith("Abstract:"):
                        abstract_text = abstract_text[9:].strip()
                    paper_info["abstract"] = abstract_text
                    break

            if "abstract" not in paper_info:
                paper_info["abstract"] = "N/A"

            # 关键词
            keywords = []
            keyword_selectors = [".doc-abstract-kwd", ".keywords", ".keyword"]

            for selector in keyword_selectors:
                keyword_elements = soup.select(selector)
                if keyword_elements:
                    for keyword in keyword_elements:
                        keyword_text = keyword.get_text(strip=True)
                        if keyword_text:
                            keywords.append(keyword_text)
                    break

            paper_info["keywords"] = ", ".join(keywords) if keywords else "N/A"

            # DOI
            doi_selectors = [".doi", ".doc-abstract-doi", "[data-doi]"]

            for selector in doi_selectors:
                doi_elem = soup.select_one(selector)
                if doi_elem:
                    doi_text = doi_elem.get_text(strip=True)
                    if "doi" in doi_text.lower():
                        paper_info["doi"] = doi_text
                        break

            if "doi" not in paper_info:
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

        for year in years:
            year_papers = self.search_papers_by_year(year)

            # 获取每篇论文的详细信息
            detailed_papers = []
            for i, paper in enumerate(year_papers):
                print(f"正在获取第 {i + 1}/{len(year_papers)} 篇论文的详细信息...")
                details = self.get_paper_details(paper["url"])
                if details:
                    details["year"] = year
                    detailed_papers.append(details)
                else:
                    # 如果获取详细信息失败，至少保存基本信息
                    paper["abstract"] = "N/A"
                    paper["authors"] = "N/A"
                    paper["publication_date"] = "N/A"
                    paper["keywords"] = "N/A"
                    paper["doi"] = "N/A"
                    detailed_papers.append(paper)

                time.sleep(1)  # 延时避免被封IP

            self.papers.extend(detailed_papers)
            print(f"已完成 {year} 年论文爬取，获取 {len(detailed_papers)} 篇论文")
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
            "doi",
            "url",
        ]

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for paper in self.papers:
                # 确保所有字段都存在
                row = {field: paper.get(field, "N/A") for field in fieldnames}
                writer.writerow(row)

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
    scraper = SimpleTMCScraper()

    # 爬取2023-2025年的论文
    scraper.scrape_papers([2023, 2024, 2025])

    # 保存结果
    scraper.save_to_csv()
    scraper.save_to_json()

    # 打印摘要
    scraper.print_summary()


if __name__ == "__main__":
    main()
