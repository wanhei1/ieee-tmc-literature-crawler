#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接运行TMC爬虫测试
"""

from auto_tmc_scraper import AutoTMCScraper


def test_scraper():
    """测试爬虫功能"""
    print("开始测试TMC爬虫...")

    try:
        # 创建爬虫实例（使用无头模式）
        scraper = AutoTMCScraper(headless=False)

        print("测试2023年论文搜索...")
        papers_2023 = scraper.search_tmc_papers(2023)

        print(f"2023年找到 {len(papers_2023)} 篇论文")

        if papers_2023:
            print("前3篇论文预览:")
            for i, paper in enumerate(papers_2023[:3]):
                print(f"  {i + 1}. {paper.get('title', 'No title')}")

        scraper.close()

    except Exception as e:
        print(f"测试失败: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test_scraper()
