#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的网络连接测试
"""

import requests
import time


def test_connection():
    """测试网络连接"""
    try:
        print("正在测试网络连接...")
        response = requests.get("https://www.google.com", timeout=10)
        print(f"Google连接测试: {'成功' if response.status_code == 200 else '失败'}")

        print("正在测试IEEE Xplore连接...")
        response = requests.get("https://ieeexplore.ieee.org", timeout=10)
        print(
            f"IEEE Xplore连接测试: {'成功' if response.status_code == 200 else '失败'}"
        )

        return True
    except Exception as e:
        print(f"网络连接测试失败: {e}")
        return False


def test_search():
    """测试搜索功能"""
    try:
        print("正在测试搜索功能...")
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

        # 简单搜索测试
        search_url = "https://ieeexplore.ieee.org/search/searchresult.jsp"
        params = {
            "newsearch": "true",
            "queryText": "mobile computing",
            "rowsPerPage": "5",
            "pageNumber": "1",
        }

        response = session.get(search_url, params=params, timeout=15)
        print(f"搜索测试: {'成功' if response.status_code == 200 else '失败'}")
        print(f"响应大小: {len(response.content)} 字节")

        return True
    except Exception as e:
        print(f"搜索测试失败: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("网络连接和搜索功能测试")
    print("=" * 50)

    if test_connection():
        print("\n网络连接正常，开始搜索测试...")
        test_search()
    else:
        print("\n网络连接失败，请检查网络设置")

    print("\n测试完成！")
