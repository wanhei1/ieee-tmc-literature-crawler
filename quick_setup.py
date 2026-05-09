#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速安装和运行TMC爬虫
自动安装所需依赖并运行爬虫
"""

import subprocess
import sys
import os


def install_packages():
    """安装必要的Python包"""
    packages = ["selenium", "webdriver-manager", "requests", "beautifulsoup4", "lxml"]

    print("正在安装必要的Python包...")
    for package in packages:
        print(f"安装 {package}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✓ {package} 安装成功")
        except subprocess.CalledProcessError:
            print(f"✗ {package} 安装失败")
            return False

    print("所有包安装完成！")
    return True


def check_chrome():
    """检查Chrome浏览器是否已安装"""
    try:
        # Windows
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Users\{}\AppData\Local\Google\Chrome\Application\chrome.exe".format(
                os.getenv("USERNAME", "")
            ),
        ]

        for path in chrome_paths:
            if os.path.exists(path):
                print("✓ 找到Chrome浏览器")
                return True

        print("⚠ 未找到Chrome浏览器")
        print("请从 https://www.google.com/chrome/ 下载安装Chrome浏览器")
        return False

    except Exception as e:
        print(f"检查Chrome时出错: {e}")
        return False


def run_scraper():
    """运行爬虫"""
    print("\n开始运行TMC论文爬虫...")

    try:
        # 检查auto_tmc_scraper.py是否存在
        scraper_file = "auto_tmc_scraper.py"
        if not os.path.exists(scraper_file):
            print(f"错误: 找不到 {scraper_file}")
            print("请确保auto_tmc_scraper.py文件在当前目录中")
            return False

        # 运行爬虫
        subprocess.check_call([sys.executable, scraper_file])
        return True

    except subprocess.CalledProcessError as e:
        print(f"运行爬虫时出错: {e}")
        return False
    except KeyboardInterrupt:
        print("\n用户中断程序")
        return True


def main():
    """主函数"""
    print("TMC论文爬虫快速安装和运行工具")
    print("=" * 50)

    # 检查Chrome浏览器
    if not check_chrome():
        print("\n请先安装Chrome浏览器后再运行此程序")
        return

    # 安装Python包
    print("\n1. 安装Python依赖包...")
    if not install_packages():
        print("依赖包安装失败，程序退出")
        return

    # 运行爬虫
    print("\n2. 运行爬虫...")
    choice = input("是否现在运行爬虫？(y/n，默认y): ").strip().lower()
    if choice not in ["n", "no"]:
        if run_scraper():
            print("\n✓ 爬虫运行完成")
        else:
            print("\n✗ 爬虫运行失败")

    print("\n程序结束")
    input("按Enter键退出...")


if __name__ == "__main__":
    main()
