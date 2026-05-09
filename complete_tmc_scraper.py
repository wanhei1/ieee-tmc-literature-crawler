#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IEEE Transactions on Mobile Computing 完整论文爬取工具
专门用于获取2023-2025年的所有论文
"""

import requests
from bs4 import BeautifulSoup
import json
import csv
import time
import re
from urllib.parse import urljoin, quote
from datetime import datetime
import os


class CompleteTMCScraper:
    def __init__(self):
        self.base_url = "https://ieeexplore.ieee.org"
        self.session = requests.Session()

        # 更新请求头以模拟真实浏览器
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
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
        self.target_years = [2023, 2024, 2025]

    def get_volume_issues_by_year(self, year):
        """根据年份获取期刊的卷号和期号信息"""
        # TMC期刊的卷号信息（需要根据实际情况调整）
        volume_mapping = {
            2023: {"volume": 22, "issues": list(range(1, 13))},  # 2023年第22卷，12期
            2024: {"volume": 23, "issues": list(range(1, 13))},  # 2024年第23卷，12期
            2025: {
                "volume": 24,
                "issues": list(range(1, 7)),
            },  # 2025年第24卷，目前只到6期
        }
        return volume_mapping.get(year, {"volume": 0, "issues": []})

    def search_by_volume_issue(self, year, volume, issue):
        """通过卷号和期号搜索论文"""
        print(f"搜索 {year} 年第 {volume} 卷第 {issue} 期...")

        # 构建搜索URL
        search_params = {
            "newsearch": "true",
            "queryText": f'("Publication Title":"IEEE Transactions on Mobile Computing") AND ("Publication Year":{year}) AND ("Volume":{volume}) AND ("Issue":{issue})',
            "highlight": "true",
            "returnType": "SEARCH",
            "matchPubs": "true",
            "rowsPerPage": "100",
            "pageNumber": "1",
        }

        papers = []

        try:
            search_url = f"{self.base_url}/search/searchresult.jsp"
            response = self.session.get(search_url, params=search_params, timeout=20)

            if response.status_code == 200:
                # 尝试解析搜索结果
                papers_found = self.parse_search_results(response.text, year)
                papers.extend(papers_found)
                print(f"  找到 {len(papers_found)} 篇论文")
            else:
                print(f"  搜索失败，状态码: {response.status_code}")

        except Exception as e:
            print(f"  搜索出错: {e}")

        return papers

    def search_by_year_comprehensive(self, year):
        """使用多种策略comprehensive搜索指定年份的所有论文"""
        print(f"\n{'=' * 60}")
        print(f"开始comprehensive搜索 {year} 年的所有TMC论文")
        print("=" * 60)

        all_papers = []

        # 策略1: 直接按年份搜索
        print(f"\n策略1: 直接按年份搜索 {year}")
        year_papers = self.search_by_year_direct(year)
        all_papers.extend(year_papers)

        # 策略2: 按卷号期号搜索
        print(f"\n策略2: 按卷号期号搜索 {year}")
        volume_info = self.get_volume_issues_by_year(year)
        if volume_info["volume"] > 0:
            for issue in volume_info["issues"]:
                issue_papers = self.search_by_volume_issue(
                    year, volume_info["volume"], issue
                )
                all_papers.extend(issue_papers)
                time.sleep(1)  # 避免请求过于频繁

        # 策略3: 通过期刊主页获取
        print(f"\n策略3: 通过期刊主页获取 {year}")
        journal_papers = self.get_papers_from_journal_page(year)
        all_papers.extend(journal_papers)

        # 去重
        unique_papers = self.remove_duplicates(all_papers)
        print(f"\n{year} 年总计找到 {len(unique_papers)} 篇unique论文")

        return unique_papers

    def search_by_year_direct(self, year):
        """直接按年份搜索"""
        search_strategies = [
            f'("Publication Title":"IEEE Transactions on Mobile Computing") AND ("Publication Year":{year})',
            f'"IEEE Transactions on Mobile Computing" AND {year}',
            f'"TMC" AND {year} AND "mobile computing"',
            f"mobile computing {year} TMC",
        ]

        all_papers = []

        for i, query in enumerate(search_strategies):
            print(f"  尝试搜索策略 {i + 1}: {query[:50]}...")

            try:
                papers = self.execute_search(query, year)
                if papers:
                    print(f"    找到 {len(papers)} 篇论文")
                    all_papers.extend(papers)
                    break  # 找到结果就停止尝试其他策略
                else:
                    print("    未找到论文")
            except Exception as e:
                print(f"    搜索失败: {e}")
                continue

            time.sleep(2)  # 策略间延时

        return all_papers

    def execute_search(self, query, year):
        """执行具体的搜索请求"""
        papers = []
        page = 1
        max_pages = 20  # 限制最大页数

        while page <= max_pages:
            try:
                search_params = {
                    "newsearch": "true",
                    "queryText": query,
                    "highlight": "true",
                    "returnType": "SEARCH",
                    "matchPubs": "true",
                    "rowsPerPage": "100",
                    "pageNumber": str(page),
                }

                search_url = f"{self.base_url}/search/searchresult.jsp"
                response = self.session.get(
                    search_url, params=search_params, timeout=20
                )

                if response.status_code == 200:
                    page_papers = self.parse_search_results(response.text, year)

                    if page_papers:
                        papers.extend(page_papers)
                        print(f"      第 {page} 页: {len(page_papers)} 篇论文")
                        page += 1
                        time.sleep(1)
                    else:
                        print(f"      第 {page} 页: 无更多论文")
                        break
                else:
                    print(f"      第 {page} 页请求失败: {response.status_code}")
                    break

            except Exception as e:
                print(f"      第 {page} 页出错: {e}")
                break

        return papers

    def parse_search_results(self, html_content, year):
        """解析搜索结果页面"""
        soup = BeautifulSoup(html_content, "html.parser")
        papers = []

        # 尝试多种选择器来查找论文
        selectors = [
            "div.List-results-items",
            ".result-item",
            ".search-result-item",
            'div[class*="result"]',
        ]

        for selector in selectors:
            result_items = soup.select(selector)
            if result_items:
                print(
                    f"        使用选择器 '{selector}' 找到 {len(result_items)} 个结果"
                )

                for item in result_items:
                    paper = self.extract_paper_info(item, year)
                    if paper and self.is_tmc_paper(paper):
                        papers.append(paper)
                break

        return papers

    def extract_paper_info(self, item, year):
        """从搜索结果项中提取论文信息"""
        try:
            paper = {"year": year}

            # 提取标题和链接
            title_selectors = [
                "h3 a",
                "h2 a",
                ".title a",
                '[class*="title"] a',
                'a[href*="/document/"]',
            ]

            for selector in title_selectors:
                title_elem = item.select_one(selector)
                if title_elem:
                    paper["title"] = title_elem.get_text(strip=True)
                    href = title_elem.get("href")
                    if href:
                        paper["url"] = (
                            urljoin(self.base_url, href)
                            if href.startswith("/")
                            else href
                        )
                    break

            # 提取作者信息
            author_selectors = [
                ".author",
                ".authors",
                '[class*="author"]',
                ".metadata .author",
            ]

            for selector in author_selectors:
                author_elem = item.select_one(selector)
                if author_elem:
                    paper["authors"] = author_elem.get_text(strip=True)
                    break

            # 提取发表信息
            pub_selectors = [".publication", ".pub-info", '[class*="publication"]']

            for selector in pub_selectors:
                pub_elem = item.select_one(selector)
                if pub_elem:
                    paper["publication_info"] = pub_elem.get_text(strip=True)
                    break

            # 检查是否包含必要信息
            if "title" in paper and paper["title"]:
                return paper
            else:
                return None

        except Exception as e:
            print(f"        提取论文信息出错: {e}")
            return None

    def is_tmc_paper(self, paper):
        """判断是否是TMC期刊的论文"""
        if not paper:
            return False

        # 检查标题、作者、发表信息中是否包含TMC相关关键词
        text_to_check = " ".join(
            [
                paper.get("title", ""),
                paper.get("authors", ""),
                paper.get("publication_info", ""),
                paper.get("url", ""),
            ]
        ).lower()

        tmc_keywords = [
            "mobile computing",
            "ieee transactions on mobile computing",
            "tmc",
            "ieee tmc",
        ]

        return any(keyword in text_to_check for keyword in tmc_keywords)

    def get_papers_from_journal_page(self, year):
        """从期刊主页获取论文（可能需要JavaScript支持）"""
        print(f"  尝试从期刊主页获取 {year} 年论文...")

        journal_urls = [
            f"{self.base_url}/xpl/RecentIssue.jsp?punumber=7755",
            f"{self.base_url}/xpl/mostRecentIssue.jsp?punumber=7755",
        ]

        papers = []

        for url in journal_urls:
            try:
                response = self.session.get(url, timeout=15)
                if response.status_code == 200:
                    # 这里可能需要Selenium来处理JavaScript
                    print(f"    访问成功: {url}")
                    # 由于JavaScript限制，暂时返回空列表
                else:
                    print(f"    访问失败: {url}, 状态码: {response.status_code}")
            except Exception as e:
                print(f"    访问出错: {url}, 错误: {e}")

        return papers

    def remove_duplicates(self, papers):
        """根据标题和URL去重"""
        seen = set()
        unique_papers = []

        for paper in papers:
            # 使用标题和URL作为唯一标识
            identifier = (
                paper.get("title", "").strip().lower(),
                paper.get("url", "").strip(),
            )

            if identifier not in seen and identifier[0]:  # 确保标题不为空
                seen.add(identifier)
                unique_papers.append(paper)

        return unique_papers

    def enrich_paper_details(self, paper):
        """获取论文的详细信息"""
        if not paper.get("url"):
            return paper

        try:
            print(f"    获取详细信息: {paper['title'][:50]}...")
            response = self.session.get(paper["url"], timeout=15)

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, "html.parser")

                # 获取摘要
                abstract_selectors = [
                    ".abstract-text",
                    ".abstract",
                    ".summary",
                    '[class*="abstract"]',
                ]
                for selector in abstract_selectors:
                    abstract_elem = soup.select_one(selector)
                    if abstract_elem:
                        abstract = abstract_elem.get_text(strip=True)
                        if abstract.startswith("Abstract:"):
                            abstract = abstract[9:].strip()
                        paper["abstract"] = abstract
                        break

                # 获取关键词
                keyword_selectors = [
                    "a.doc-abstract-kwd",
                    ".keywords a",
                    '[class*="keyword"] a',
                ]
                keywords = []
                for selector in keyword_selectors:
                    keyword_elems = soup.select(selector)
                    if keyword_elems:
                        keywords = [elem.get_text(strip=True) for elem in keyword_elems]
                        break
                paper["keywords"] = ", ".join(keywords) if keywords else "N/A"

                # 获取DOI
                doi_selectors = [".doc-abstract-doi", ".doi", '[class*="doi"]']
                for selector in doi_selectors:
                    doi_elem = soup.select_one(selector)
                    if doi_elem:
                        paper["doi"] = doi_elem.get_text(strip=True)
                        break

                # 获取发表日期
                date_selectors = [
                    ".doc-abstract-pubdate",
                    ".publication-date",
                    '[class*="date"]',
                ]
                for selector in date_selectors:
                    date_elem = soup.select_one(selector)
                    if date_elem:
                        paper["publication_date"] = date_elem.get_text(strip=True)
                        break

            time.sleep(0.5)  # 避免请求过于频繁

        except Exception as e:
            print(f"    获取详细信息失败: {e}")

        return paper

    def scrape_all_years(self):
        """爬取所有目标年份的论文"""
        print("开始爬取IEEE Transactions on Mobile Computing期刊论文")
        print(f"目标年份: {self.target_years}")
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        all_papers = []

        for year in self.target_years:
            try:
                year_papers = self.search_by_year_comprehensive(year)

                if year_papers:
                    print(f"\n开始获取 {year} 年论文的详细信息...")
                    detailed_papers = []

                    for i, paper in enumerate(year_papers):
                        print(f"  进度: {i + 1}/{len(year_papers)}")
                        detailed_paper = self.enrich_paper_details(paper)
                        detailed_papers.append(detailed_paper)

                        # 每10篇论文保存一次，防止数据丢失
                        if (i + 1) % 10 == 0:
                            self.save_progress(detailed_papers, year)

                    all_papers.extend(detailed_papers)
                    print(f"\n{year} 年完成，共获取 {len(detailed_papers)} 篇论文")
                else:
                    print(f"\n{year} 年未找到论文")

                # 年份间休息
                if year != self.target_years[-1]:
                    print("等待5秒后继续下一年...")
                    time.sleep(5)

            except KeyboardInterrupt:
                print(f"\n用户中断，保存已获取的数据...")
                break
            except Exception as e:
                print(f"\n{year} 年爬取出错: {e}")
                continue

        self.papers = all_papers
        print(f"\n总计获取 {len(all_papers)} 篇论文")
        print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        return all_papers

    def save_progress(self, papers, year):
        """保存进度，防止数据丢失"""
        filename = f"tmc_papers_{year}_progress.json"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(papers, f, ensure_ascii=False, indent=2)
            print(f"    进度已保存到 {filename}")
        except Exception as e:
            print(f"    保存进度失败: {e}")

    def save_to_csv(self, filename="tmc_papers_complete.csv"):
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
            "publication_info",
        ]

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for paper in self.papers:
                row = {}
                for field in fieldnames:
                    value = paper.get(field, "N/A")
                    # 清理数据，移除换行符等
                    if isinstance(value, str):
                        value = re.sub(r"\s+", " ", value).strip()
                    row[field] = value
                writer.writerow(row)

        print(f"论文数据已保存到 {filename}")

    def save_to_json(self, filename="tmc_papers_complete.json"):
        """保存为JSON文件"""
        if not self.papers:
            print("没有论文数据可保存")
            return

        with open(filename, "w", encoding="utf-8") as jsonfile:
            json.dump(self.papers, jsonfile, ensure_ascii=False, indent=2)

        print(f"论文数据已保存到 {filename}")

    def generate_report(self):
        """生成爬取报告"""
        if not self.papers:
            print("没有论文数据")
            return

        print("\n" + "=" * 60)
        print("IEEE Transactions on Mobile Computing 论文爬取报告")
        print("=" * 60)

        # 按年份统计
        year_stats = {}
        for paper in self.papers:
            year = paper.get("year", "Unknown")
            year_stats[year] = year_stats.get(year, 0) + 1

        print(f"总计论文数: {len(self.papers)}")
        print(f"爬取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        print("\n按年份分布:")
        for year in sorted(year_stats.keys()):
            count = year_stats[year]
            print(f"  {year}: {count} 篇")

        # 数据质量统计
        print("\n数据质量统计:")
        complete_abstracts = sum(
            1 for p in self.papers if p.get("abstract") and p.get("abstract") != "N/A"
        )
        complete_keywords = sum(
            1 for p in self.papers if p.get("keywords") and p.get("keywords") != "N/A"
        )
        complete_dois = sum(
            1 for p in self.papers if p.get("doi") and p.get("doi") != "N/A"
        )

        print(
            f"  有摘要的论文: {complete_abstracts}/{len(self.papers)} ({complete_abstracts / len(self.papers) * 100:.1f}%)"
        )
        print(
            f"  有关键词的论文: {complete_keywords}/{len(self.papers)} ({complete_keywords / len(self.papers) * 100:.1f}%)"
        )
        print(
            f"  有DOI的论文: {complete_dois}/{len(self.papers)} ({complete_dois / len(self.papers) * 100:.1f}%)"
        )

        # 显示论文样例
        print("\n论文样例:")
        for i, paper in enumerate(self.papers[:3]):
            print(f"\n{i + 1}. {paper.get('title', 'N/A')}")
            print(f"   年份: {paper.get('year', 'N/A')}")
            print(f"   作者: {paper.get('authors', 'N/A')[:100]}...")
            print(f"   DOI: {paper.get('doi', 'N/A')}")

        print("\n" + "=" * 60)

        # 保存报告到文件
        report_filename = (
            f"tmc_scraping_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        with open(report_filename, "w", encoding="utf-8") as f:
            f.write(f"IEEE Transactions on Mobile Computing 论文爬取报告\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"总计论文数: {len(self.papers)}\n\n")
            f.write("按年份分布:\n")
            for year in sorted(year_stats.keys()):
                f.write(f"  {year}: {year_stats[year]} 篇\n")
            f.write(f"\n数据质量:\n")
            f.write(f"  完整摘要: {complete_abstracts}/{len(self.papers)}\n")
            f.write(f"  完整关键词: {complete_keywords}/{len(self.papers)}\n")
            f.write(f"  完整DOI: {complete_dois}/{len(self.papers)}\n")

        print(f"详细报告已保存到 {report_filename}")


def main():
    """主函数"""
    scraper = CompleteTMCScraper()

    try:
        # 开始爬取
        papers = scraper.scrape_all_years()

        if papers:
            # 保存结果
            scraper.save_to_csv()
            scraper.save_to_json()

            # 生成报告
            scraper.generate_report()
        else:
            print("未获取到任何论文数据")
            print("\n建议:")
            print("1. 检查网络连接")
            print("2. 尝试使用Selenium版本的爬虫")
            print("3. 手动访问IEEE Xplore网站获取数据")

    except KeyboardInterrupt:
        print("\n程序被用户中断")
        if scraper.papers:
            print("保存已获取的数据...")
            scraper.save_to_csv()
            scraper.save_to_json()
            scraper.generate_report()
    except Exception as e:
        print(f"程序运行出错: {e}")
        if scraper.papers:
            print("保存已获取的数据...")
            scraper.save_to_csv()
            scraper.save_to_json()


if __name__ == "__main__":
    main()
