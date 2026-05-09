#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接访问IEEE Xplore期刊页面获取TMC论文
"""

import requests
from bs4 import BeautifulSoup
import json
import time


def direct_journal_access():
    """直接访问TMC期刊页面"""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    )

    # 尝试访问不同的TMC期刊URL
    tmc_urls = [
        "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=7755",
        "https://ieeexplore.ieee.org/xpl/tocresult.jsp?isnumber=4359833",
        "https://ieeexplore.ieee.org/xpl/mostRecentIssue.jsp?punumber=7755",
    ]

    for url in tmc_urls:
        print(f"\n访问: {url}")
        try:
            response = session.get(url, timeout=15)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, "html.parser")

                # 查找可能的期号或文章链接
                links = soup.find_all("a", href=True)

                paper_links = []
                issue_links = []

                for link in links:
                    href = link.get("href", "")
                    text = link.get_text(strip=True)

                    if "/document/" in href:
                        paper_links.append(
                            {
                                "title": text,
                                "url": href,
                                "full_url": f"https://ieeexplore.ieee.org{href}"
                                if href.startswith("/")
                                else href,
                            }
                        )
                    elif "/xpl/tocresult.jsp" in href or "isnumber=" in href:
                        issue_links.append(
                            {
                                "title": text,
                                "url": href,
                                "full_url": f"https://ieeexplore.ieee.org{href}"
                                if href.startswith("/")
                                else href,
                            }
                        )

                print(f"找到 {len(paper_links)} 个论文链接")
                print(f"找到 {len(issue_links)} 个期号链接")

                # 显示前几个链接
                if paper_links:
                    print("\n论文链接示例:")
                    for i, link in enumerate(paper_links[:5]):
                        print(f"  {i + 1}. {link['title']}")
                        print(f"     URL: {link['full_url']}")

                if issue_links:
                    print("\n期号链接示例:")
                    for i, link in enumerate(issue_links[:5]):
                        print(f"  {i + 1}. {link['title']}")
                        print(f"     URL: {link['full_url']}")

                # 如果找到期号链接，访问第一个
                if issue_links:
                    print(f"\n访问第一个期号链接...")
                    first_issue = issue_links[0]
                    try:
                        issue_response = session.get(
                            first_issue["full_url"], timeout=15
                        )
                        if issue_response.status_code == 200:
                            issue_soup = BeautifulSoup(
                                issue_response.content, "html.parser"
                            )
                            issue_papers = issue_soup.find_all(
                                "a", href=lambda x: x and "/document/" in x
                            )
                            print(f"期号中找到 {len(issue_papers)} 篇论文")

                            for i, paper in enumerate(issue_papers[:3]):
                                print(f"  {i + 1}. {paper.get_text(strip=True)}")
                    except Exception as e:
                        print(f"访问期号失败: {e}")

                # 保存页面用于分析
                filename = f"direct_access_{url.split('/')[-1].split('?')[0]}.html"
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(response.text)
                print(f"页面已保存到: {filename}")

        except Exception as e:
            print(f"访问失败: {e}")

    # 尝试手动构建搜索URL
    print(f"\n{'=' * 60}")
    print("尝试手动构建的搜索URL")
    print("=" * 60)

    search_urls = [
        "https://ieeexplore.ieee.org/search/searchresult.jsp?newsearch=true&queryText=mobile%20computing&highlight=true&returnType=SEARCH&matchPubs=true&ranges=2024_2024_Year&returnFacets=ALL",
        "https://ieeexplore.ieee.org/search/searchresult.jsp?newsearch=true&queryText=TMC&highlight=true&returnType=SEARCH&matchPubs=true&ranges=2024_2024_Year",
        'https://ieeexplore.ieee.org/search/searchresult.jsp?newsearch=true&queryText="IEEE%20Transactions%20on%20Mobile%20Computing"&highlight=true&returnType=SEARCH&matchPubs=true',
    ]

    for url in search_urls:
        print(f"\n访问搜索URL: {url}")
        try:
            response = session.get(url, timeout=15)
            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, "html.parser")

                # 查找搜索结果
                result_items = soup.find_all("div", class_="List-results-items")
                if not result_items:
                    result_items = soup.find_all("div", class_="result-item")

                print(f"找到 {len(result_items)} 个搜索结果")

                for i, item in enumerate(result_items[:3]):
                    title_elem = item.find("h3") or item.find("h2") or item.find("a")
                    if title_elem:
                        print(f"  {i + 1}. {title_elem.get_text(strip=True)}")

                # 保存搜索结果
                filename = (
                    f"search_result_{len(search_urls) - search_urls.index(url)}.html"
                )
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(response.text)
                print(f"搜索结果已保存到: {filename}")

        except Exception as e:
            print(f"搜索失败: {e}")


if __name__ == "__main__":
    direct_journal_access()
