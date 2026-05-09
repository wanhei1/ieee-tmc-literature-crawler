#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TMC论文爬取工具 - 快速启动脚本
让用户选择要使用的爬虫版本
"""

import os
import sys
import subprocess


def print_header():
    """打印程序标题"""
    print("=" * 60)
    print("IEEE Transactions on Mobile Computing (TMC) 论文爬取工具")
    print("=" * 60)
    print()


def print_menu():
    """打印菜单选项"""
    print("请选择要使用的爬虫版本:")
    print()
    print("1. 简化版本 (simple_scraper.py) - 推荐")
    print("   - 最稳定，代码简洁")
    print("   - 适合大多数情况")
    print()
    print("2. 完整版本 (tmc_scraper.py)")
    print("   - 功能最全面")
    print("   - 包含更多错误处理")
    print()
    print("3. Selenium版本 (selenium_scraper.py)")
    print("   - 使用真实浏览器渲染")
    print("   - 可以处理JavaScript内容")
    print("   - 需要安装ChromeDriver")
    print()
    print("4. 测试版本 (test_scraper.py)")
    print("   - 快速验证网络连接和基本功能")
    print("   - 只获取少量数据用于测试")
    print()
    print("5. 安装依赖包")
    print("   - 安装所需的Python包")
    print()
    print("0. 退出程序")
    print()


def install_dependencies():
    """安装依赖包"""
    print("正在安装依赖包...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True,
        )
        print("依赖包安装完成！")
    except subprocess.CalledProcessError as e:
        print(f"依赖包安装失败: {e}")
    except FileNotFoundError:
        print("错误：找不到requirements.txt文件")


def run_scraper(script_name):
    """运行指定的爬虫脚本"""
    if not os.path.exists(script_name):
        print(f"错误：找不到文件 {script_name}")
        return

    print(f"正在运行 {script_name}...")
    print("按 Ctrl+C 可以中断程序")
    print("-" * 50)

    try:
        subprocess.run([sys.executable, script_name], check=True)
    except subprocess.CalledProcessError as e:
        print(f"程序运行失败: {e}")
    except KeyboardInterrupt:
        print("\n程序被用户中断")


def main():
    """主函数"""
    while True:
        print_header()
        print_menu()

        try:
            choice = input("请输入选项 (0-5): ").strip()

            if choice == "0":
                print("感谢使用TMC论文爬取工具！")
                break
            elif choice == "1":
                run_scraper("simple_scraper.py")
            elif choice == "2":
                run_scraper("tmc_scraper.py")
            elif choice == "3":
                print("注意：Selenium版本需要安装ChromeDriver")
                confirm = input("确定要继续吗？(y/n): ").strip().lower()
                if confirm in ["y", "yes"]:
                    run_scraper("selenium_scraper.py")
            elif choice == "4":
                run_scraper("test_scraper.py")
            elif choice == "5":
                install_dependencies()
            else:
                print("无效的选项，请重新选择")

            if choice != "0":
                input("\n按回车键继续...")

        except KeyboardInterrupt:
            print("\n\n程序被用户中断")
            break
        except Exception as e:
            print(f"发生错误: {e}")
            input("按回车键继续...")


if __name__ == "__main__":
    main()
