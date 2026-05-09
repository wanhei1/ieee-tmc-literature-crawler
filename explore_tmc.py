#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接访问TMC期刊页面
"""

import requests
from bs4 import BeautifulSoup
import json


def explore_tmc_journal():
    """探索TMC期刊页面"""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
    )

    # TMC期刊的直接链接
    journal_urls = [
        "https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=7755",
        "https://ieeexplore.ieee.org/xpl/tocresult.jsp?isnumber=4359833",
        "https://ieeexplore.ieee.org/document/9999999",  # 这个会失败，但能看到页面结构
    ]

    for url in journal_urls:
        print(f"\n{'=' * 60}")
        print(f"访问: {url}")
        print("=" * 60)

        try:
            response = session.get(url, timeout=15)
            print(f"HTTP状态码: {response.status_code}")
            print(f"响应大小: {len(response.content)} 字节")

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, "html.parser")

                # 查找期刊相关信息
                title = soup.find("title")
                if title:
                    print(f"页面标题: {title.get_text()}")

                # 查找可能的论文链接
                document_links = soup.find_all(
                    "a", href=lambda x: x and "/document/" in x
                )
                print(f"找到 {len(document_links)} 个文档链接")

                if document_links:
                    print("前5个文档链接:")
                    for i, link in enumerate(document_links[:5]):
                        print(f"  {i + 1}. {link.get_text(strip=True)[:80]}...")
                        print(f"     链接: {link.get('href')}")

                # 查找期刊期号信息
                issue_links = soup.find_all(
                    "a", href=lambda x: x and "tocresult.jsp" in x
                )
                print(f"找到 {len(issue_links)} 个期号链接")

                if issue_links:
                    print("前3个期号链接:")
                    for i, link in enumerate(issue_links[:3]):
                        print(f"  {i + 1}. {link.get_text(strip=True)}")
                        print(f"     链接: {link.get('href')}")

                # 保存HTML用于分析
                filename = f"tmc_page_{url.split('/')[-1].replace('.jsp', '').replace('?', '_')}.html"
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(response.text)
                print(f"已保存页面到: {filename}")

            else:
                print("HTTP请求失败")

        except Exception as e:
            print(f"请求失败: {e}")


def try_alternative_search():
    """尝试替代搜索方法"""
    print(f"\n{'=' * 60}")
    print("尝试替代搜索方法")
    print("=" * 60)

    session = requests.Session()
    session.headers.update(
        {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    )

    # 使用IEEE的API搜索
    api_url = "https://ieeexplore.ieee.org/rest/search"

    search_data = {
        "newsearch": True,
        "queryText": "Mobile Computing",
        "highlight": True,
        "returnFacets": ["ALL"],
        "returnType": "SEARCH",
        "matchPubs": True,
        "rowsPerPage": 25,
        "pageNumber": 1,
    }

    try:
        response = session.post(api_url, json=search_data, timeout=15)
        print(f"API搜索状态码: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"API响应键: {list(data.keys())}")

            if "records" in data:
                print(f"找到 {len(data['records'])} 条记录")
                for i, record in enumerate(data["records"][:3]):
                    print(f"  {i + 1}. {record.get('articleTitle', 'N/A')}")

            # 保存API响应
            with open("api_response.json", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print("已保存API响应到 api_response.json")

    except Exception as e:
        print(f"API请求失败: {e}")


if __name__ == "__main__":
    explore_tmc_journal()
    try_alternative_search()
