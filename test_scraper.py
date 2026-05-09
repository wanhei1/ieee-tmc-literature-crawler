#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC论文爬取工具 - 测试版本
用于快速测试爬虫功能
"""

import requests
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin


class TMCTestScraper:
    def __init__(self):
        self.base_url = "https://ieeexplore.ieee.org"
        self.session = requests.Session()

        # 设置请求头
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

    def test_connection(self):
        """测试网络连接"""
        try:
            response = self.session.get(self.base_url, timeout=10)
            print(f"网络连接测试: {'成功' if response.status_code == 200 else '失败'}")
            return response.status_code == 200
        except Exception as e:
            print(f"网络连接测试失败: {e}")
            return False

    def test_search(self, year=2024, limit=5):
        """测试搜索功能，获取少量论文"""
        print(f"测试搜索 {year} 年的前 {limit} 篇论文...")

        search_url = "https://ieeexplore.ieee.org/search/searchresult.jsp"
        params = {
            "newsearch": "true",
            "queryText": f'("Publication Year":{year}) AND ("Publication Title":"IEEE Transactions on Mobile Computing")',
            "rowsPerPage": str(limit),
            "pageNumber": "1",
        }

        try:
            response = self.session.get(search_url, params=params, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            # 查找论文链接
            paper_links = soup.find_all("h3", class_="result-item-title")

            if not paper_links:
                print("没有找到论文")
                return []

            papers = []
            for i, link_elem in enumerate(paper_links[:limit]):
                try:
                    link_tag = link_elem.find("a")
                    if link_tag:
                        href = link_tag.get("href")
                        if href:
                            paper_url = urljoin(self.base_url, str(href))
                            paper_title = link_tag.get_text(strip=True)

                            papers.append(
                                {"title": paper_title, "url": paper_url, "year": year}
                            )

                            print(f"{i + 1}. {paper_title}")
                except Exception as e:
                    print(f"处理第 {i + 1} 篇论文时出错: {e}")
                    continue

            return papers

        except Exception as e:
            print(f"搜索测试失败: {e}")
            return []

    def test_paper_details(self, paper_url):
        """测试获取论文详细信息"""
        try:
            response = self.session.get(paper_url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            # 获取基本信息
            title_elem = soup.find("h1", class_="document-title")
            title = title_elem.get_text(strip=True) if title_elem else "N/A"

            authors = []
            author_elements = soup.find_all("span", class_="authors-info-name")
            for author in author_elements:
                authors.append(author.get_text(strip=True))

            paper_info = {
                "title": title,
                "authors": ", ".join(authors),
                "url": paper_url,
            }

            return paper_info

        except Exception as e:
            print(f"获取论文详情失败: {e}")
            return None


def main():
    """测试主函数"""
    scraper = TMCTestScraper()

    # 测试网络连接
    if not scraper.test_connection():
        print("网络连接失败，请检查网络设置")
        return

    # 测试搜索功能
    papers = scraper.test_search(2024, 3)

    if papers:
        print(f"\n成功找到 {len(papers)} 篇论文")

        # 测试获取第一篇论文的详细信息
        if papers:
            print("\n测试获取第一篇论文的详细信息...")
            first_paper = papers[0]
            details = scraper.test_paper_details(first_paper["url"])

            if details:
                print("成功获取论文详细信息:")
                print(f"标题: {details['title']}")
                print(f"作者: {details['authors']}")
                print(f"链接: {details['url']}")
            else:
                print("获取论文详细信息失败")
    else:
        print("搜索测试失败")


if __name__ == "__main__":
    main()
