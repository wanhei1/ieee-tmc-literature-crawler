#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC论文搜索调试工具
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


def debug_search():
    """调试搜索功能"""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
    )

    # 尝试不同的搜索策略
    search_strategies = [
        {
            "name": "策略1: 精确搜索",
            "params": {
                "newsearch": "true",
                "queryText": '("Publication Year":2024) AND ("Publication Title":"IEEE Transactions on Mobile Computing")',
                "rowsPerPage": "25",
                "pageNumber": "1",
            },
        },
        {
            "name": "策略2: 简化搜索",
            "params": {
                "newsearch": "true",
                "queryText": "IEEE Transactions on Mobile Computing 2024",
                "rowsPerPage": "25",
                "pageNumber": "1",
            },
        },
        {
            "name": "策略3: 期刊名称搜索",
            "params": {
                "newsearch": "true",
                "queryText": "TMC 2024",
                "rowsPerPage": "25",
                "pageNumber": "1",
            },
        },
    ]

    base_url = "https://ieeexplore.ieee.org"
    search_url = "https://ieeexplore.ieee.org/search/searchresult.jsp"

    for strategy in search_strategies:
        print(f"\n{'=' * 60}")
        print(f"尝试 {strategy['name']}")
        print(f"查询参数: {strategy['params']['queryText']}")
        print("=" * 60)

        try:
            response = session.get(search_url, params=strategy["params"], timeout=15)
            print(f"HTTP状态码: {response.status_code}")
            print(f"响应大小: {len(response.content)} 字节")

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, "html.parser")

                # 查找可能的论文元素
                selectors = [
                    "h3.result-item-title",
                    ".result-item-title",
                    ".List-results-items",
                    ".result-item",
                    "h3",
                    'a[href*="/document/"]',
                ]

                found_any = False
                for selector in selectors:
                    elements = soup.select(selector)
                    if elements:
                        print(f"找到 {len(elements)} 个元素使用选择器: {selector}")
                        found_any = True

                        # 显示前几个元素的内容
                        for i, elem in enumerate(elements[:3]):
                            print(
                                f"  元素 {i + 1}: {elem.get_text(strip=True)[:100]}..."
                            )
                            if elem.find("a"):
                                link = elem.find("a")
                                if link.get("href"):
                                    print(f"    链接: {link.get('href')}")
                        break

                if not found_any:
                    print("未找到任何论文元素")

                    # 检查是否有错误信息
                    error_messages = soup.find_all(
                        text=lambda text: "error" in text.lower()
                        or "not found" in text.lower()
                    )
                    if error_messages:
                        print("可能的错误信息:")
                        for msg in error_messages[:3]:
                            print(f"  {msg.strip()}")

                    # 保存HTML用于调试
                    with open(
                        f"debug_response_{strategy['name'].replace(' ', '_')}.html",
                        "w",
                        encoding="utf-8",
                    ) as f:
                        f.write(response.text)
                    print(
                        f"已保存响应到 debug_response_{strategy['name'].replace(' ', '_')}.html"
                    )
            else:
                print("HTTP请求失败")

        except Exception as e:
            print(f"请求失败: {e}")


if __name__ == "__main__":
    debug_search()
