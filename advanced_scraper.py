#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC论文爬取工具 - 改进版本
使用多种策略来爬取IEEE Transactions on Mobile Computing的论文
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import re
from urllib.parse import urljoin, quote


class AdvancedTMCScraper:
    def __init__(self):
        self.base_url = "https://ieeexplore.ieee.org"
        self.session = requests.Session()

        # 更完整的请求头
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Cache-Control": "max-age=0",
            }
        )

        self.papers = []

    def try_search_strategies(self, year):
        """尝试多种搜索策略"""
        strategies = [
            # 策略1：直接搜索期刊名称和年份
            {
                "name": "期刊名称搜索",
                "url": "https://ieeexplore.ieee.org/search/searchresult.jsp",
                "params": {
                    "action": "search",
                    "newsearch": "true",
                    "matchBoolean": "true",
                    "queryText": f'("Document Title":"IEEE Transactions on Mobile Computing") AND ("Publication Year":{year})',
                    "highlight": "true",
                    "returnType": "SEARCH",
                    "matchPubs": "true",
                    "rowsPerPage": "100",
                },
            },
            # 策略2：使用期刊ID搜索
            {
                "name": "期刊ID搜索",
                "url": "https://ieeexplore.ieee.org/search/searchresult.jsp",
                "params": {
                    "action": "search",
                    "newsearch": "true",
                    "queryText": f'("Source Title":"IEEE Transactions on Mobile Computing") AND ("Publication Year":{year})',
                    "highlight": "true",
                    "returnType": "SEARCH",
                    "matchPubs": "true",
                    "rowsPerPage": "100",
                },
            },
            # 策略3：使用简单关键词搜索
            {
                "name": "关键词搜索",
                "url": "https://ieeexplore.ieee.org/search/searchresult.jsp",
                "params": {
                    "action": "search",
                    "newsearch": "true",
                    "queryText": f"mobile computing {year}",
                    "highlight": "true",
                    "returnType": "SEARCH",
                    "matchPubs": "true",
                    "rowsPerPage": "100",
                },
            },
        ]

        for strategy in strategies:
            print(f"\n尝试策略: {strategy['name']}")
            try:
                papers = self.search_with_strategy(strategy, year)
                if papers:
                    print(f"策略 '{strategy['name']}' 成功找到 {len(papers)} 篇论文")
                    return papers
                else:
                    print(f"策略 '{strategy['name']}' 未找到论文")
            except Exception as e:
                print(f"策略 '{strategy['name']}' 失败: {e}")
                continue

        return []

    def search_with_strategy(self, strategy, year):
        """使用指定策略搜索"""
        papers = []
        page = 1

        while page <= 5:  # 限制最多5页
            try:
                params = strategy["params"].copy()
                params["pageNumber"] = str(page)

                response = self.session.get(strategy["url"], params=params, timeout=20)
                response.raise_for_status()

                # 保存响应用于调试
                with open(
                    f"search_response_{strategy['name'].replace(' ', '_')}_page_{page}.html",
                    "w",
                    encoding="utf-8",
                ) as f:
                    f.write(response.text)

                soup = BeautifulSoup(response.content, "html.parser")

                # 尝试多种选择器来查找论文
                paper_selectors = [
                    "div.List-results-items h3 a",
                    ".List-results-items .result-item-title a",
                    ".search-result-item h3 a",
                    ".result-item-title a",
                    "h3.result-item-title a",
                    'a[href*="/document/"]',
                ]

                page_papers = []
                for selector in paper_selectors:
                    links = soup.select(selector)
                    if links:
                        print(f"使用选择器 '{selector}' 找到 {len(links)} 个链接")
                        for link in links:
                            href = link.get("href")
                            title = link.get_text(strip=True)

                            if href and "/document/" in href and title:
                                # 检查是否是TMC期刊的论文
                                if self.is_tmc_paper(link, soup):
                                    paper_url = urljoin(self.base_url, href)
                                    page_papers.append(
                                        {"title": title, "url": paper_url, "year": year}
                                    )
                        break

                if page_papers:
                    print(f"第 {page} 页找到 {len(page_papers)} 篇TMC论文")
                    papers.extend(page_papers)

                    # 检查是否有下一页
                    next_buttons = soup.select("a.next-btn:not(.disabled)")
                    if not next_buttons:
                        break

                    page += 1
                    time.sleep(2)
                else:
                    print(f"第 {page} 页未找到论文")
                    break

            except Exception as e:
                print(f"搜索第 {page} 页时出错: {e}")
                break

        return papers

    def is_tmc_paper(self, link, soup):
        """检查是否是TMC期刊的论文"""
        # 检查链接周围的文本
        parent = link.parent
        while parent and parent.name != "body":
            text = parent.get_text(strip=True).lower()
            if "mobile computing" in text and "ieee" in text:
                return True
            parent = parent.parent

        # 检查整个页面是否包含TMC相关信息
        page_text = soup.get_text().lower()
        if "ieee transactions on mobile computing" in page_text:
            return True

        return False

    def get_paper_details(self, paper_url):
        """获取论文详细信息"""
        try:
            response = self.session.get(paper_url, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            paper_info = {}

            # 标题
            title_selectors = ["h1.document-title", "h1", ".document-title"]
            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    paper_info["title"] = title_elem.get_text(strip=True)
                    break

            # 作者
            authors = []
            author_selectors = [
                "span.authors-info-name",
                ".authors-info-name",
                ".author-name",
            ]
            for selector in author_selectors:
                author_elements = soup.select(selector)
                if author_elements:
                    for author in author_elements:
                        authors.append(author.get_text(strip=True))
                    break
            paper_info["authors"] = ", ".join(authors) if authors else "N/A"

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

            # 发表日期
            date_selectors = [".doc-abstract-pubdate", ".publication-date"]
            for selector in date_selectors:
                date_elem = soup.select_one(selector)
                if date_elem:
                    paper_info["publication_date"] = date_elem.get_text(strip=True)
                    break

            if "publication_date" not in paper_info:
                paper_info["publication_date"] = "N/A"

            # 关键词
            keywords = []
            keyword_selectors = ["a.doc-abstract-kwd", ".doc-abstract-kwd"]
            for selector in keyword_selectors:
                keyword_elements = soup.select(selector)
                if keyword_elements:
                    for keyword in keyword_elements:
                        keywords.append(keyword.get_text(strip=True))
                    break
            paper_info["keywords"] = ", ".join(keywords) if keywords else "N/A"

            # DOI
            doi_selectors = [".doc-abstract-doi", ".doi"]
            for selector in doi_selectors:
                doi_elem = soup.select_one(selector)
                if doi_elem:
                    paper_info["doi"] = doi_elem.get_text(strip=True)
                    break

            if "doi" not in paper_info:
                paper_info["doi"] = "N/A"

            paper_info["url"] = paper_url

            return paper_info

        except Exception as e:
            print(f"获取论文详情时出错: {paper_url}, 错误: {e}")
            return None

    def scrape_papers(self, years=[2023, 2024, 2025]):
        """爬取指定年份的论文"""
        print("开始爬取TMC期刊论文...")
        print(f"目标年份: {years}")

        for year in years:
            print(f"\n{'=' * 60}")
            print(f"开始爬取 {year} 年的论文")
            print("=" * 60)

            # 尝试不同的搜索策略
            year_papers = self.try_search_strategies(year)

            if year_papers:
                print(
                    f"\n找到 {len(year_papers)} 篇 {year} 年的论文，开始获取详细信息..."
                )

                detailed_papers = []
                for i, paper in enumerate(year_papers):
                    print(
                        f"\n[{i + 1}/{len(year_papers)}] 处理论文: {paper['title'][:50]}..."
                    )

                    details = self.get_paper_details(paper["url"])
                    if details:
                        details["year"] = year
                        detailed_papers.append(details)
                    else:
                        # 保存基本信息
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

                    time.sleep(1)  # 避免过于频繁的请求

                self.papers.extend(detailed_papers)
                print(
                    f"\n{year} 年完成！获取了 {len(detailed_papers)} 篇论文的详细信息"
                )
            else:
                print(f"\n{year} 年未找到任何论文")

            time.sleep(3)  # 年份间延时

        print(f"\n{'=' * 60}")
        print(f"爬取完成！总共获取 {len(self.papers)} 篇论文")
        print("=" * 60)

        return self.papers

    def save_to_csv(self, filename="tmc_papers_advanced.csv"):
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

    def save_to_json(self, filename="tmc_papers_advanced.json"):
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

        print("\n" + "=" * 60)
        print("TMC论文爬取结果摘要 (改进版)")
        print("=" * 60)

        # 按年份统计
        year_count = {}
        for paper in self.papers:
            year = paper.get("year", "Unknown")
            year_count[year] = year_count.get(year, 0) + 1

        print(f"总计论文数: {len(self.papers)}")
        print("\n按年份分布:")
        for year, count in sorted(year_count.items()):
            print(f"  {year}: {count} 篇")

        # 显示论文示例
        print("\n论文示例:")
        for i, paper in enumerate(self.papers[:3]):
            print(f"\n{i + 1}. {paper.get('title', 'N/A')}")
            print(f"   作者: {paper.get('authors', 'N/A')}")
            print(f"   年份: {paper.get('year', 'N/A')}")
            print(f"   URL: {paper.get('url', 'N/A')}")

        print("=" * 60)


def main():
    """主函数"""
    scraper = AdvancedTMCScraper()

    try:
        # 爬取论文
        papers = scraper.scrape_papers([2024, 2023, 2025])

        # 保存结果
        scraper.save_to_csv()
        scraper.save_to_json()

        # 打印摘要
        scraper.print_summary()

    except KeyboardInterrupt:
        print("\n用户中断了程序")
        if scraper.papers:
            print("保存已获取的数据...")
            scraper.save_to_csv()
            scraper.save_to_json()
            scraper.print_summary()
    except Exception as e:
        print(f"程序运行出错: {e}")
        if scraper.papers:
            print("保存已获取的数据...")
            scraper.save_to_csv()
            scraper.save_to_json()


if __name__ == "__main__":
    main()
